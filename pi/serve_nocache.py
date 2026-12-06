"""Serves the phone page with no-cache headers, plus the optional plain-English helper:
  GET  /ask/health  -> {"ok": true, "model": ...} when the Mac Mini's offline model answers
  POST /ask {"text": "..."} -> {"commands": [...], "reply": "...", "ms": n}
  POST /see {"image": "<JPEG base64>"} -> {"ahead", "clear", "suggest", "why", "ms"} (camera page, advisory only)
The helper only suggests whitelisted commands (robo_llm.py); the phone runs them over Bluetooth."""
import base64, json, sys, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import robo_llm

VERSION = "1.2.0"   # helper release (semantic versioning)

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
            self.reply(200, robo_llm.act(d["goal"], scan, int(ip) if ip is not None else None,
                                         [str(h)[:60] for h in (d.get("history") or [])][:10]))
        except Exception:
            self.reply(200, {"action": "done", "why": "The offline model didn't answer, so the rover stops."})

    def do_see(self):
        """Camera page: one JPEG in, a description and a suggested move out. Nothing is sent to the rover."""
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > robo_llm.MAX_IMAGE_B64 + 200:
                return self.reply(413, {"ahead": "Picture missing or too large.", "suggest": "none"})
            img = str(json.loads(self.rfile.read(n)).get("image", ""))
            img = img.split(",", 1)[1] if img.startswith("data:") else img
            base64.b64decode(img[:64] + "=" * (-len(img[:64]) % 4), validate=True)   # quick sanity check
            self.reply(200, robo_llm.see(img))
        except Exception:
            self.reply(200, {"ahead": "The offline model didn't answer.", "clear": False, "suggest": "none",
                             "why": "", "ms": 0})

port, directory = int(sys.argv[1]), sys.argv[2]
ThreadingHTTPServer(("", port), partial(NoCache, directory=directory)).serve_forever()
