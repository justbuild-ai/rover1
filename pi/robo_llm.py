"""Turn a plain-English request into rover commands with an offline model on a computer running Ollama.
Used by serve_nocache.py (POST /ask). Everything the model returns is checked against a whitelist;
the phone page shows the plan and runs it over Bluetooth. The model never talks to the rover directly."""
import json, os, re, time, urllib.request

# Where the offline model runs (Ollama). Set in robocar.env next to this file (see robocar.env.example).
OLLAMA = os.environ.get("ROBO_OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.environ.get("ROBO_MODEL", "gemma4:latest")   # ~2 s per request; qwen3:14b also works but is slower

ACTIONS = {"go", "follow", "pause", "fwd", "back", "left", "right", "faster", "slower", "status"}
SETTINGS = {  # name: (min, max), same ranges as the firmware
    "speed": (60, 255), "minspeed": (60, 255), "slow": (20, 200), "steer": (10, 150), "stop": (8, 100),
    "clear": (20, 200), "gain": (0, 100), "turn": (80, 255), "backup": (0, 2000), "sweepmin": (0, 90),
    "sweepmax": (90, 180), "sweepstep": (3, 30), "stepms": (20, 300), "width": (5, 50), "stuck": (500, 10000),
    "follow": (15, 80), "edge": (0, 1), "move": (100, 3000), "turnms": (50, 2000), "trim": (-30, 30)}
MAX_STEPS, MAX_WAIT = 30, 60
CM_PER_S = 36.0        # average of sensor runs 2026-12-05 (33 and 40 cm/s), speed 130, trim 15; expect +-20%
SPINUP_CM = 4.0        # distance lost getting up to speed, per drive step
DEG_PER_STEP = 45      # one left/right step at turnms 395 (calibrated: 8 steps ~ 360 deg, +/- ~15 deg on carpet)
MAX_DRIVE_CM = 600

PROMPT = """You turn a person's request into commands for a small robot rover. Reply with JSON only:
{"commands": [...], "reply": "<one short sentence saying what the rover will do>"}

Commands (strings, run in order):
- "go"        explore the room on its own, avoiding obstacles
- "follow"    follow the nearest object (a person) at a set distance
- "pause"     stop everything
- "fwd" / "back"   drive one short step (about 16 cm) forward / backward
- "left" / "right" turn about 45 degrees in place
- "faster" / "slower"  change top speed by 10
- "drive N"   drive straight N centimetres (1-600). Use this for any distance. 1 foot = 30 cm, 1 metre = 100 cm
- "reverse N" drive backward N centimetres (1-300)
- "turn left N" / "turn right N"  turn N degrees in place (a full circle / 360 = "turn left 360")
- "wait N"    wait N seconds (1-60) before the next command
- "<setting> N" change a setting:
    speed 60-255 (top speed, normal 130), stop 8-100 (cm, stop this close to things, normal 32),
    follow 15-80 (cm kept from the person, normal 30), turnms 50-2000 (ms per turn step, 250 = about 45 deg),
    move 100-3000 (ms per drive step, 600 = about 16 cm / 6 inches),
    trim -30 to 30 (straight-line correction in %: positive steers right, negative steers left, normal 0)

Rules:
- For a distance or an angle ALWAYS use drive / reverse / turn. Never use "go" for a distance: "go" starts free exploring.
- A turn of 90 degrees = two "left" or two "right". Turn around (180 degrees) = four. Spin / full circle (360 degrees) = eight.
- "follow N" only changes the distance. To also start following, add "follow" after it.
- "speed N" only changes the speed. It does not start driving.

Examples:
"follow me from further away" -> ["follow 50", "follow"]
"turn around" -> ["left", "left", "left", "left"]
"do a full spin" -> ["turn left 360"]
"drive 10 feet and do a 360" -> ["drive 300", "turn left 360"]
"back up half a metre" -> ["reverse 50"]
"come forward a bit" -> ["fwd", "fwd"]
"stop" -> ["pause"]
"it drifts left, set trim 5" -> ["trim 5"]
- "for N seconds" on a mode = that mode, then "wait N", then "pause".
- At most 12 commands. If the request is unsafe, unclear or not about driving, return no commands and say why in reply.
- Never invent commands that are not in the list."""

def clean(cmds):
    out = []
    items = [re.sub(r"\s*[:=]\s*|\s+to\s+", " ", str(c).strip().lower()) for c in (cmds if isinstance(cmds, list) else [])]
    merged = []  # the model sometimes splits "speed 200" into "speed", "200" (or 200)
    for c in items:
        if merged and re.fullmatch(r"\d{1,5}", c) and (merged[-1] in SETTINGS.keys() | {"wait", "drive", "reverse"}
                                                       or re.fullmatch(r"turn (left|right)", merged[-1])):
            merged[-1] += " " + c
        else:
            merged.append(c)
    for c in merged:
        if c in ACTIONS:
            out.append(c); continue
        t = re.fullmatch(r"turn\s+(left|right)\s+(\d{1,4})", c)
        if t:   # degrees -> whole 45-degree steps
            out += [t[1]] * max(1, round(min(int(t[2]), 720) / DEG_PER_STEP)); continue
        dv = re.fullmatch(r"(drive|reverse)\s+(\d{1,4})", c)
        if dv:  # centimetres -> timed steps of at most 3 s at the measured speed
            cm = min(int(dv[2]), MAX_DRIVE_CM if dv[1] == "drive" else 300)
            step = "fwd" if dv[1] == "drive" else "back"
            per_step = 3000 / 1000 * CM_PER_S - SPINUP_CM          # most a single 3 s step covers
            while cm >= 3:
                part = min(cm, per_step)
                out += [f"move {max(100, round((part + SPINUP_CM) / CM_PER_S * 1000))}", step]; cm -= part
            out.append("move 600")      # back to the normal step length
            continue
        m = re.fullmatch(r"([a-z]+)\s+(\d{1,5})", c)
        if m and m[1] == "wait":
            out.append(f"wait {max(1, min(MAX_WAIT, int(m[2])))}"); continue
        if m and m[1] in SETTINGS:
            lo, hi = SETTINGS[m[1]]
            out.append(f"{m[1]} {max(lo, min(hi, int(m[2])))}"); continue
        return None, f"The model suggested something the rover doesn't know ({c}), so nothing will run."
    return out[:MAX_STEPS], None

def ask(text, model=MODEL):
    text = text.strip()[:300]
    body = {"model": model, "stream": False, "format": "json", "think": False,
            "options": {"temperature": 0}, "keep_alive": "30m",
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]}
    t = time.time()
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = json.load(r)["message"]["content"]
    try:
        data = json.loads(raw)
    except ValueError:
        return {"commands": [], "reply": "The model's answer didn't make sense. Try saying it differently.", "ms": 0}
    cmds, err = clean(data.get("commands"))
    return {"commands": cmds or [], "reply": err or str(data.get("reply", ""))[:200],
            "ms": int((time.time() - t) * 1000)}

if __name__ == "__main__":
    import sys
    m = sys.argv[1] if len(sys.argv) > 1 else MODEL
    for q in ["explore the room but slower", "turn around and come back toward me",
              "follow me but keep more distance", "go forward three steps then turn right",
              "explore for 20 seconds then stop", "drive off the stairs", "what's the weather"]:
        print(q, "->", ask(q, m))


# ---------- Observe -> decide -> act (one step per call) ----------
ACT_PROMPT = """You drive a small robot rover one step at a time toward a goal. Each turn you get what its
distance sensor sees right now and the last few steps. Pick exactly ONE next action.
Reply with JSON only: {"action": "...", "why": "<short reason, under 12 words>"}

Actions:
- "fwd"   drive forward about 16 cm (the rover refuses if something is closer than 15 cm ahead)
- "back"  drive backward about 16 cm (no sensor behind, use sparingly)
- "left"  turn about 45 degrees left in place
- "right" turn about 45 degrees right in place
- "done"  the goal is reached, or it cannot be reached

Sensor: distances in cm to the nearest object in each direction; 300 means nothing within 3 m.
"in_path" is the nearest object directly in front, within the rover's width. Only "fwd" is safe
when in_path is above 40. Never repeat a turn back and forth more than twice; pick a side and commit.

Camera: "camera" lists objects the camera recognises right now, each with where it is (left, ahead, right)
and size (how much of the picture's height it fills, 0-1; bigger = closer). An empty list [] means the camera is
on but recognises nothing it knows. "off" means there is no camera.
Finding an object named in the goal:
- If it is in the camera list: turn toward it (left/right) until it is "ahead", then "fwd" toward it.
- If it is not in the list: turn one way ("left") to look around; after a full circle (8 turns) without
  seeing it, drive "fwd" to a new spot (only if safe) and look around again.
- The sensor still decides safety: never "fwd" when in_path is 40 or less, even toward the target."""

SECTORS = [("right", 30, 59), ("front_right", 60, 83), ("ahead", 84, 96), ("front_left", 97, 120), ("left", 121, 150)]
MAX_LOOP_STEPS = 20

def summarize(scan, in_path):
    """scan: {angle: cm} from the rover's SCAN line (90 = ahead, lower = right)."""
    obs = {}
    for name, lo, hi in SECTORS:
        vals = [cm for a, cm in scan.items() if lo <= int(a) <= hi]
        obs[name] = min(vals) if vals else 300
    obs["in_path"] = in_path if in_path is not None else obs["ahead"]
    return obs

COCO = ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
        "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow",
        "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
        "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard",
        "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
        "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
        "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote", "keyboard",
        "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors",
        "teddy bear", "hair drier", "toothbrush"]
ALIASES = {"people": "person", "someone": "person", "me": "person", "human": "person", "sofa": "couch",
           "table": "dining table", "plant": "potted plant", "phone": "cell phone", "puppy": "dog",
           "kitty": "cat", "ball": "sports ball", "fridge": "refrigerator", "television": "tv"}
FOUND_CM = 45         # found = target straight ahead (seen now, or lost from view up close) and the sensor reads this close
HANDOVER_S = 20       # target seen straight ahead this recently, then gone: too close for the camera, the sensor takes over
# Measured 2026-12-07 with a large potted plant, camera 25 cm up: recognised at 3 ft (box bottom at 0.58 of the
# picture), not at 1 ft 6 in or 1 ft (mostly pot, few leaves). Box size can't judge distance: tall things fill the
# picture from 3 ft. So the camera leads to about 3 ft and the ultrasonic sensor finishes the approach.
_seen_ahead = {}      # target label -> time it was last seen straight ahead
SEARCH_TURNS = 8      # 8 turns of about 45 degrees = one full circle
# The camera is fixed to the chassis, not on the sensor's servo (the camera phone is far too big and heavy for the
# SG90 and the sensor bracket). The sensor's sweep does not move the camera, so to look around for a target the
# whole rover turns. A camera small enough to ride on the servo would remove this.
_search_turns = {}    # target label -> turns made since it was last seen
ROAM_CM = 60          # after the look around: roam forward while the sensor reads at least this

def target_of(goal):
    """The object a 'find' goal names, as a detector label, or None."""
    g = " " + re.sub(r"[^a-z ]", " ", str(goal).lower()) + " "
    for name in sorted(COCO, key=len, reverse=True):
        if f" {name} " in g or f" {name}s " in g:
            return name
    for word, name in ALIASES.items():
        if f" {word} " in g:
            return name
    return None

def camera_view(objects):
    """Detector boxes -> [{label, where, size}] for the model."""
    out = []
    for o in objects or []:
        x1, y1, x2, y2 = o["box"]
        out.append({"label": o["label"], "where": where(o["box"]), "size": round(y2 - y1, 2)})
    return out[:10]

def act(goal, scan, in_path=None, history=(), model=MODEL, camera=None):
    """camera: detector objects from a fresh picture, or None when no camera is running."""
    obs = summarize(scan, in_path)
    hist = list(history)[-6:]
    view = camera_view(camera) if camera is not None else "off"
    target = target_of(goal)
    if not target and re.search(r"\b(find|look for|search|where)\b", str(goal).lower()):
        return {"action": "done", "why": "Find what? Name something the camera knows, for example: find a person, "
                "find the dog, find a plant, find a chair.", "obs": obs, "camera": view, "ms": 0}
    if target and camera is None:   # a find can't be steered blind (and the model would guess)
        return {"action": "done", "why": "No fresh camera picture in 7 s, so the find stopped. Check the camera "
                "phone is on and showing pictures.", "obs": obs, "camera": view, "ms": 0}
    if target and isinstance(view, list):   # "found it" and the close approach are decided here, not by the model
        # Ahead = box centre in the middle band, or a wide box (a close target) that covers the picture's centre line.
        mine = [o for o in (camera or []) if o["label"] == target]
        ahead_now = any(where(o["box"]) == "ahead" or o["box"][0] < 0.5 < o["box"][2] for o in mine)
        in_view = any(v["label"] == target for v in view)
        if not hist:   # a new goal starts its own search
            _search_turns.pop(target, None)
        if in_view:
            _search_turns[target] = 0   # lost again later: one fresh look around
        if ahead_now:
            _seen_ahead[target] = time.time()
        recent = time.time() - _seen_ahead.get(target, 0) < HANDOVER_S
        if (ahead_now or (recent and not in_view)) and obs["in_path"] <= FOUND_CM:
            return {"action": "done", "why": f"Found the {target}: straight ahead, {obs['in_path']} cm away.",
                    "obs": obs, "found": target, "camera": view, "ms": 0}
        if recent and not in_view:
            _seen_ahead[target] = time.time()   # keep the hand-over going while the sensor closes in
            return {"action": "fwd", "why": f"The {target} was straight ahead; now too close for the camera, "
                    f"closing in on the sensor ({obs['in_path']} cm).", "obs": obs, "camera": view, "ms": 0}
        if in_view and not ahead_now:   # seen off to one side: turn toward it
            # A full turn (~45 deg) is most of the camera's ~60 deg view, so a target near the middle would swing to
            # the other side (seen 2026-12-07: left-right ping-pong). Near the middle: a half turn ("small").
            cx = (mine[0]["box"][0] + mine[0]["box"][2]) / 2
            side = "left" if cx < 0.5 else "right"
            small = 0.2 <= cx <= 0.8
            return {"action": side, "small": small, "why": f"The {target} is to the {side}; "
                    f"{'nudging' if small else 'turning'} to face it.", "obs": obs, "camera": view, "ms": 0}
        if ahead_now and obs["in_path"] > 40:   # straight ahead and the sensor agrees there is room
            return {"action": "fwd", "why": f"The {target} is straight ahead; driving toward it ({obs['in_path']} cm "
                    "clear).", "obs": obs, "camera": view, "ms": 0}
        if not in_view:   # search: one look around, then roam
            # One full circle first (the camera does not sweep with the sensor). Then roam: drive while the sensor
            # reads 60 cm or more, the camera checking every step; at an obstacle turn to the more open side.
            # (Before 2026-12-07 it circled again after every single step: 20 steps went ~90% to turning.)
            n = _search_turns.get(target, 0)
            if n < SEARCH_TURNS:
                _search_turns[target] = n + 1
                return {"action": "left", "why": f"Looking for the {target}: turning the rover to look around "
                        f"(turn {n + 1} of {SEARCH_TURNS}).", "obs": obs, "camera": view, "ms": 0}
            if obs["in_path"] >= ROAM_CM:
                return {"action": "fwd", "roam": True, "why": f"No {target} in view; roaming forward to look "
                        f"({obs['in_path']} cm clear).", "obs": obs, "camera": view, "ms": 0}
            side = "left" if max(obs["left"], obs["front_left"]) >= max(obs["right"], obs["front_right"]) else "right"
            return {"action": side, "why": f"No {target} in view; blocked at {obs['in_path']} cm, turning {side} "
                    "where it is more open.", "obs": obs, "camera": view, "ms": 0}
    user = json.dumps({"goal": str(goal)[:200], "sensor": obs, "camera": view, "last_steps": hist})
    body = {"model": model, "stream": False, "format": "json", "think": False,
            "options": {"temperature": 0}, "keep_alive": "30m",
            "messages": [{"role": "system", "content": ACT_PROMPT}, {"role": "user", "content": user}]}
    t = time.time()
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = json.load(r)["message"]["content"]
    try:
        data = json.loads(raw)
    except ValueError:
        data = {}
    action = str(data.get("action", "")).strip().lower()
    if action not in {"fwd", "back", "left", "right", "done"}:
        action, why = "done", "Model gave no valid action, stopping."
    else:
        why = str(data.get("why", ""))[:100]
    if action == "fwd" and obs["in_path"] <= 25:   # belt and braces on top of the rover's 15 cm check
        action, why = "done", f"Blocked {obs['in_path']} cm ahead, stopping instead of driving."
    return {"action": action, "why": why, "obs": obs, "camera": view, "ms": int((time.time() - t) * 1000)}


# ---------- See: describe one camera picture (advisory only, never drives) ----------
SEE_PROMPT = """You are the forward camera of a small floor rover, mounted 10 to 30 cm above the floor, indoors. Look at the picture
and reply with JSON only:
{"ahead": "<what is directly ahead, under 12 words>", "clear": true or false,
 "suggest": "fwd" | "left" | "right" | "back" | "none", "why": "<short reason, under 12 words>"}
"clear" means the floor straight ahead looks free for at least half a metre. Suggest "fwd" only when clear.
Rugs, mats, carpet, floor patterns, shadows, light patches and flat thresholds are floor, not obstacles: the rover
drives over them. Set clear false only for something that stands up in the way (furniture, walls, boxes, legs,
people, pets, cables or a step down).
If the picture is too dark, blurry or blocked, set clear false, suggest "none" and say so."""

SEE_ACTIONS = {"fwd", "left", "right", "back", "none"}
# Optional object detector (YOLO service on a computer on the home network). Unset = Gemma only.
YOLO_URL = os.environ.get("ROBO_YOLO_URL", "")   # e.g. http://<mac-mini>:8091/detect

# Labels dropped before display, veto and find: outdoor vehicles cannot be indoors, and the camera sees the
# rover's own chassis (black frame, wheels, wires) at the bottom of every picture, which the detector calls
# "motorcycle" or "train" (ISS-019).
IGNORE_LABELS = {"motorcycle", "train", "bus", "car", "truck", "airplane", "boat", "bicycle"}

def detect(image_b64):
    """Labeled boxes from the YOLO service: [{label, conf, box: [x1, y1, x2, y2] as 0-1 of the picture}]."""
    if not YOLO_URL:
        return [], None
    try:
        req = urllib.request.Request(YOLO_URL, json.dumps({"image": image_b64}).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            d = json.load(r)
        objs = [o for o in (d.get("objects") or []) if o.get("label") not in IGNORE_LABELS][:20]
        for o in objs:   # optional outline from a segmentation model: passed on for drawing only, never for driving
            if "mask" in o:
                o["mask"] = clean_mask(o["mask"])
                if not o["mask"]:
                    del o["mask"]
        return objs, d.get("ms")
    except Exception:
        return [], None

def clean_mask(mask, max_points=80):
    """Outline [[x, y], ...] as 0-1 of the picture: numbers clamped and rounded, at most max_points, else []."""
    try:
        pts = [[min(1.0, max(0.0, round(float(x), 3))), min(1.0, max(0.0, round(float(y), 3)))] for x, y in mask]
    except (TypeError, ValueError):
        return []
    if len(pts) > max_points:
        pts = pts[::-(-len(pts) // max_points)]
    return pts if len(pts) >= 3 else []

def where(box):
    cx = (box[0] + box[2]) / 2
    return "left" if cx < 0.35 else "right" if cx > 0.65 else "ahead"
MAX_IMAGE_B64 = 1_500_000      # about 1.1 MB of JPEG; the page sends ~30-60 KB

def see(image_b64, model=MODEL, objects=None, yolo_ms=None):
    """image_b64: JPEG as base64 (no data: prefix). Returns what the model sees; suggestions are not executed.
    objects: detector results already in hand (the helper runs the detector first and this in the background)."""
    if objects is None:
        objects, yolo_ms = detect(image_b64)
    found = ", ".join(f"{o['label']} {where(o['box'])} ({int(o['conf'] * 100)}%)" for o in objects) or "none"
    body = {"model": model, "stream": False, "format": "json", "think": False,
            "options": {"temperature": 0}, "keep_alive": "30m",
            "messages": [{"role": "system", "content": SEE_PROMPT},
                         {"role": "user", "content": f"Camera picture. Object detector found: {found}.",
                          "images": [image_b64]}]}
    t = time.time()
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = json.load(r)["message"]["content"]
    try:
        data = json.loads(raw)
    except ValueError:
        data = {}
    suggest = str(data.get("suggest", "none")).strip().lower()
    clear = data.get("clear") is True
    if suggest not in SEE_ACTIONS:
        suggest = "none"
    if suggest == "fwd" and not clear:       # never suggest driving into something the model itself flagged
        suggest = "none"
    return {"ahead": str(data.get("ahead", "No answer"))[:120], "clear": clear, "suggest": suggest,
            "why": str(data.get("why", ""))[:100], "ms": int((time.time() - t) * 1000),
            "objects": objects, "yolo_ms": yolo_ms}
