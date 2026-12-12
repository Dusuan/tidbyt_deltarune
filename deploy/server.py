#!/usr/bin/env python3
"""Tiny always-on server for Render (or any host).

- Every PUSH_INTERVAL seconds: runs deploy/push_to_tidbyt.sh, which renders
  deltarune.star and pushes it into the Tidbyt's rotation.
- Serves GET /           -> status page with the latest render
          GET /healthz    -> "ok"
          GET /latest.webp -> last rendered image
- On Render's free plan, services sleep after ~15 min without inbound HTTP
  traffic, so it pings its own public URL (RENDER_EXTERNAL_URL) to stay awake.
"""
import html
import os
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUSH_SCRIPT = os.path.join(APP_DIR, "deploy", "push_to_tidbyt.sh")
LATEST = "/tmp/latest.webp"
PUSH_INTERVAL = int(os.environ.get("PUSH_INTERVAL", "300"))
PING_INTERVAL = int(os.environ.get("KEEPALIVE_INTERVAL", "600"))
SELF_URL = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")

state = {"last_push": None, "last_ok": None, "last_output": "not run yet", "pushes": 0}
lock = threading.Lock()


def push_once():
    env = dict(os.environ, KEEP_WEBP=LATEST)
    try:
        res = subprocess.run([PUSH_SCRIPT], env=env, capture_output=True, text=True, timeout=120)
        ok, out = res.returncode == 0, (res.stdout + res.stderr).strip()
    except Exception as e:  # keep the loop alive no matter what
        ok, out = False, repr(e)
    # Never log or show the token, even if a tool echoes it.
    token = os.environ.get("TIDBYT_API_TOKEN")
    if token:
        out = out.replace(token, "<token>")
    with lock:
        state["last_push"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        state["last_ok"] = ok
        state["last_output"] = out[-2000:]
        state["pushes"] += 1
    print(f"[push] ok={ok} {out[-300:]}", flush=True)


def push_loop():
    while True:
        start = time.monotonic()
        push_once()
        time.sleep(max(5, PUSH_INTERVAL - (time.monotonic() - start)))


def keepalive_loop():
    if not SELF_URL:
        return
    while True:
        time.sleep(PING_INTERVAL)
        try:
            urllib.request.urlopen(f"{SELF_URL}/healthz", timeout=20).read()
        except Exception as e:
            print(f"[keepalive] {e!r}", flush=True)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.path == "/healthz":
            return self._send(200, b"ok", "text/plain")
        if self.path.startswith("/latest.webp"):
            if not os.path.exists(LATEST):
                return self._send(404, b"no render yet", "text/plain")
            with open(LATEST, "rb") as f:
                return self._send(200, f.read(), "image/webp")
        if self.path == "/":
            with lock:
                s = dict(state)
            page = f"""<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=60>
<title>Deltarune Tidbyt</title>
<body style="background:#120c22;color:#ddd;font-family:monospace;padding:2em">
<h1>Deltarune Tidbyt</h1>
<img src="/latest.webp?{s['pushes']}" width=512 height=256 style="image-rendering:pixelated;background:#000">
<p>pushes: {s['pushes']} &middot; last: {s['last_push']} &middot; ok: {s['last_ok']} &middot; every {PUSH_INTERVAL}s</p>
<pre>{html.escape(s['last_output'])}</pre></body>"""
            return self._send(200, page.encode(), "text/html; charset=utf-8")
        self._send(404, b"not found", "text/plain")

    def log_message(self, *args):
        pass  # keep logs to pushes only


def main():
    threading.Thread(target=push_loop, daemon=True).start()
    threading.Thread(target=keepalive_loop, daemon=True).start()
    port = int(os.environ.get("PORT", "10000"))
    print(f"listening on :{port}, pushing every {PUSH_INTERVAL}s", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
