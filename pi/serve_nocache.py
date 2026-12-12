"""Serves the phone page with no-cache headers, plus the optional plain-English helper:
  GET  /ask/health  -> {"ok": true, "model": ...} when the Mac Mini's offline model answers
  POST /ask {"text": "..."} -> {"commands": [...], "reply": "...", "ms": n}
  POST /see {"image": "<JPEG base64>"} -> {"ahead", "clear", "suggest", "why", "ms"} (camera page, advisory only)
  POST /frame {"image": "<JPEG base64>"} stores the latest camera frame in memory (never on disk)
  GET  /frame/latest -> {"image", "age_ms", "see"} for the control page's Cam view
  GET  /frame/analysed -> {"image", "see"}: the exact picture the last answer came from, so its boxes line up
  GET  /camera/veto -> {"veto", "why", "age_ms"}: camera veto on forward steps (Plan and Goal modes)
The helper only suggests whitelisted commands (robo_llm.py); the phone runs them over Bluetooth."""
import base64, json, sys, threading, time, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import robo_llm

VERSION = "1.11.0"   # helper release (semantic versioning)

LOG_MAX_BYTES = 300_000   # camera test log (text only) never grows past about 300 KB
LATEST = {"image": None, "t": 0.0, "see": None, "see_t": 0.0, "see_image": None}
# The detector answers each picture at once (~0.1 s); the model's description and "not clear" flag (~2 s) run in
# the background at most every MODEL_EVERY_S and are reused while fresh, so the model no longer paces the camera.
MODEL_EVERY_S = 3
MODEL_MAX_AGE_S = 5   # a model answer older than this (by when its picture was taken) is not used, e.g. after a turn
MODEL = {"busy": False, "t": 0.0, "r": None}   # t = when the picture behind r was taken

def model_in_background(img, objects, yolo_ms, t_pic):
    try:
        r = robo_llm.see(img, objects=objects, yolo_ms=yolo_ms)
        MODEL["r"], MODEL["t"] = r, t_pic
    except Exception:
        pass
    finally:
        MODEL["busy"] = False   # newest camera frame and answer, memory only

# Camera veto: blocks a forward step in Plan and Goal modes. It only ever stops, never steers.
# Fails open: with no fresh camera answer there is no veto, because the ultrasonic sensor and the firmware's
# forward refusal remain the primary protection and the camera phone is optional.
VETO_MAX_AGE_S = 8          # Eye page "every 4 s" plus ~2 s of model time gives a new answer about every 6 s
VETO_CENTER = (0.3, 0.7)    # object box centre within this horizontal band = in the rover's path
VETO_LOW = 0.65             # object box bottom below this fraction of the picture height = close
VETO_MIN_CONF = 0.60
VETO_MAX_WIDTH = 0.85   # boxes this wide are floor or surfaces, not an object in the path
# only confident detections can veto (weak guesses like "suitcase" for a white box can't)

def camera_veto(target=None):
    """target: the object a Goal is looking for; it never vetoes its own approach (the sensor still does)."""
    s, age = LATEST["see"], time.time() - LATEST["see_t"]
    if not s or age > VETO_MAX_AGE_S:
        return False, "no fresh camera answer", int(age * 1000) if LATEST["see_t"] else None
    objs = s.get("objects") or []
    centred = [o for o in objs if VETO_CENTER[0] <= (o["box"][0] + o["box"][2]) / 2 <= VETO_CENTER[1]
               or o["box"][0] < 0.5 < o["box"][2] or o["label"] == target]   # covers the middle, or is the goal
    # The model's "not clear" counts only when the detector names nothing ahead: then it may be reacting to
    # something the detector doesn't know (a box, a cable). When the detector explains it (a plant 2 m away,
    # a rug read as "bed"), the box rules below decide, because the model flags anything in view (ISS-020).
    if s.get("clear") is False and not centred:
        return True, f"camera says the path is not clear ({s.get('ahead', '')[:60]})", int(age * 1000)
    for o in objs:
        x1, y1, x2, y2 = o["box"]
        if x2 - x1 >= VETO_MAX_WIDTH or o["label"] == target:   # a surface across the picture, or the goal itself
            continue
        if o.get("conf", 0) >= VETO_MIN_CONF and VETO_CENTER[0] <= (x1 + x2) / 2 <= VETO_CENTER[1] and y2 >= VETO_LOW:
            return True, f"camera sees a {o['label']} close ahead", int(age * 1000)
    return False, "camera sees the way clear", int(age * 1000)

class NoCache(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def reply(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/camera/veto"):
            v, why, age = camera_veto()
            return self.reply(200, {"veto": v, "why": why, "age_ms": age})
        if self.path.startswith("/frame/analysed"):
            return self.reply(200, {"image": LATEST["see_image"], "see": LATEST["see"]})
        if self.path.startswith("/frame/latest"):
            age = int((time.time() - LATEST["t"]) * 1000) if LATEST["t"] else None
            return self.reply(200, {"image": LATEST["image"], "age_ms": age, "see": LATEST["see"]})
        if self.path != "/ask/health":
            return super().do_GET()
        try:
            url = robo_llm.OLLAMA.replace("/api/chat", "/api/tags")
            with urllib.request.urlopen(url, timeout=3) as r:
                names = [m["name"] for m in json.load(r)["models"]]
            self.reply(200, {"ok": robo_llm.MODEL in names, "model": robo_llm.MODEL, "version": VERSION})
        except Exception:
            self.reply(200, {"ok": False, "model": robo_llm.MODEL, "version": VERSION})

    def do_POST(self):
        if self.path == "/act":
            return self.do_act()
        if self.path == "/see":
            return self.do_see()
        if self.path == "/frame":
            return self.do_frame()
        if self.path != "/ask":
            return self.reply(404, {"error": "not found"})
        try:
            n = min(int(self.headers.get("Content-Length", 0)), 2000)
            text = str(json.loads(self.rfile.read(n) or b"{}").get("text", ""))
            if not text.strip():
                return self.reply(400, {"commands": [], "reply": "Type what you want the rover to do."})
            self.reply(200, robo_llm.ask(text))
        except Exception:
            self.reply(200, {"commands": [], "reply": "The offline model didn't answer. Use the buttons."})

    def do_act(self):
        """Observe-decide-act loop: {goal, scan: {angle: cm}, in_path, history} -> one action."""
        try:
            n = min(int(self.headers.get("Content-Length", 0)), 4000)
            d = json.loads(self.rfile.read(n) or b"{}")
            scan = {int(k): int(v) for k, v in (d.get("scan") or {}).items()}
            if not scan or not str(d.get("goal", "")).strip():
                return self.reply(400, {"action": "done", "why": "Need a goal and a fresh scan."})
            ip = d.get("in_path")
            # Camera: wait (up to 7 s) for an answer from a picture taken after the last move, so the model
            # never steers by a view from before a turn. No camera running = Goal mode works as before.
            t_req, camera = time.time(), None
            if LATEST["see_t"] and t_req - LATEST["see_t"] < VETO_MAX_AGE_S:
                while LATEST["see_t"] < t_req and time.time() - t_req < 7:
                    time.sleep(0.2)
                if LATEST["see_t"] >= t_req:
                    camera = list((LATEST["see"] or {}).get("objects") or [])
            r = robo_llm.act(d["goal"], scan, int(ip) if ip is not None else None,
                             [str(h)[:60] for h in (d.get("history") or [])][:10], camera=camera)
            if r.get("action") == "fwd":
                v, why, _ = camera_veto(robo_llm.target_of(d["goal"]))
                if v and r.get("roam"):   # roaming has no destination: steer around it instead of ending
                    o = r.get("obs") or {}
                    side = "left" if max(o.get("left", 0), o.get("front_left", 0)) >= max(o.get("right", 0), o.get("front_right", 0)) else "right"
                    r.update(action=side, why=f"Camera sees something in the way ({why}); turning {side} to roam on.")
                elif v:
                    r.update(action="done", why=f"Camera veto: {why}.", veto=True)
            try:   # decisions go in the same capped text log, so a run can be scored afterwards
                with open("see_log.jsonl", "a") as f:
                    f.write(json.dumps({"t": time.strftime("%m-%d %H:%M:%S"), "act": r.get("action"),
                                        "small": r.get("small", False), "why": str(r.get("why", ""))[:120],
                                        "goal": str(d["goal"])[:60], "in_path": (r.get("obs") or {}).get("in_path")}) + "\n")
            except OSError:
                pass
            self.reply(200, r)
        except Exception:
            self.reply(200, {"action": "done", "why": "The offline model didn't answer, so the rover stops."})

    def do_frame(self):
        """Camera page: newest frame for the Cam view. Kept in memory only, replaced by the next one."""
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > robo_llm.MAX_IMAGE_B64 + 200:
                return self.reply(413, {"ok": False})
            body = json.loads(self.rfile.read(n))
            img, live = str(body.get("image", "")), body.get("live") is True
            if not img.startswith("data:image/jpeg;base64,"):
                return self.reply(400, {"ok": False})
            LATEST["image"], LATEST["t"] = img, time.time()
            self.reply(200, {"ok": True})
        except Exception:
            self.reply(200, {"ok": False})

    def do_see(self):
        """Camera page: one JPEG in, a description and a suggested move out. Nothing is sent to the rover."""
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > robo_llm.MAX_IMAGE_B64 + 200:
                return self.reply(413, {"ahead": "Picture missing or too large.", "suggest": "none"})
            body = json.loads(self.rfile.read(n))
            img, live = str(body.get("image", "")), body.get("live") is True
            img = img.split(",", 1)[1] if img.startswith("data:") else img
            base64.b64decode(img[:64] + "=" * (-len(img[:64]) % 4), validate=True)   # quick sanity check
            objects, yolo_ms = robo_llm.detect(img)
            t_pic = time.time()
            if not MODEL["busy"] and t_pic - MODEL["t"] >= MODEL_EVERY_S:
                MODEL["busy"] = True
                threading.Thread(target=model_in_background, args=(img, objects, yolo_ms, t_pic), daemon=True).start()
            m = MODEL["r"] if MODEL["r"] and t_pic - MODEL["t"] < MODEL_MAX_AGE_S else None
            r = {"ahead": m["ahead"] if m else ("Objects: " + ", ".join(o["label"] for o in objects) if objects else "Looking"),
                 "clear": m["clear"] if m else None, "suggest": m["suggest"] if m else "none",
                 "why": m["why"] if m else "", "ms": m["ms"] if m else 0, "objects": objects, "yolo_ms": yolo_ms}
            now = time.time()   # t to the millisecond: at the Live rate several answers come each second
            LATEST["see"] = dict(r, t=time.strftime("%H:%M:%S", time.localtime(now)) + ".%03d" % (now * 1000 % 1000), live=live)
            LATEST["see_t"] = now
            LATEST["see_image"] = "data:image/jpeg;base64," + img   # memory only, replaced by the next picture
            self.reply(200, r)
            try:   # test log: text only, no pictures are kept
                with open("see_log.jsonl", "a") as f:
                    f.write(json.dumps({"t": time.strftime("%m-%d %H:%M:%S"), "ahead": r["ahead"], "suggest": r["suggest"],
                                        "clear": r["clear"], "objects": [o["label"] for o in r.get("objects", [])],
                                        "boxes": [[o["label"], round(o["conf"], 2)] + [round(v, 2) for v in o["box"]]
                                                  for o in r.get("objects", [])],
                                        "ms": r["ms"], "yolo_ms": r.get("yolo_ms")}) + "\n")
                if f.tell() > LOG_MAX_BYTES:   # fixed size: keep the newest half
                    with open("see_log.jsonl") as f:
                        lines = f.readlines()
                    with open("see_log.jsonl", "w") as f:
                        f.writelines(lines[len(lines) // 2:])
            except OSError:
                pass
        except Exception:
            self.reply(200, {"ahead": "The offline model didn't answer.", "clear": False, "suggest": "none",
                             "why": "", "ms": 0})

port, directory = int(sys.argv[1]), sys.argv[2]
ThreadingHTTPServer(("", port), partial(NoCache, directory=directory)).serve_forever()
