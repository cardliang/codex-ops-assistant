#!/usr/bin/env python3
"""muse-agent: tiny authenticated command/file service for the trial server.
Binds ONLY to the server's Tailscale address. Token in ~/.muse-agent-token.
Endpoints (header X-Token required):
  GET  /ping                  -> pong
  POST /run   {cmd, timeout}  -> {exit, stdout, stderr} (bash -c, cwd=$HOME)
  POST /upload?path=/abs/path (raw body) -> {size, sha256}
  GET  /download?path=/abs/path          -> file bytes
"""
import hashlib
import hmac
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

TOKEN = open(os.path.expanduser("~/.muse-agent-token")).read().strip()
MAX_OUT = 2 * 1024 * 1024


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _auth(self):
        t = self.headers.get("X-Token", "")
        if not hmac.compare_digest(t, TOKEN):
            self._send(403, b"forbidden")
            return False
        return True

    def _send(self, code, body, ctype="text/plain"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def do_GET(self):
        if not self._auth():
            return
        u = urlparse(self.path)
        if u.path == "/ping":
            self._send(200, b"pong")
        elif u.path == "/download":
            path = parse_qs(u.query).get("path", [""])[0]
            if not os.path.isfile(path):
                self._send(404, b"not found")
                return
            size = os.path.getsize(path)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(1024 * 1024)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
        else:
            self._send(404, b"no route")

    def do_POST(self):
        if not self._auth():
            return
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n) if n else b""
        if u.path == "/run":
            try:
                req = json.loads(body or b"{}")
            except Exception:
                self._json(400, {"error": "bad json"})
                return
            cmd = req.get("cmd", "")
            timeout = min(int(req.get("timeout", 120)), 1800)
            try:
                r = subprocess.run(
                    ["bash", "-c", cmd],
                    capture_output=True,
                    timeout=timeout,
                    cwd=os.path.expanduser("~"),
                )
                self._json(200, {
                    "exit": r.returncode,
                    "stdout": r.stdout[:MAX_OUT].decode(errors="replace"),
                    "stderr": r.stderr[:MAX_OUT].decode(errors="replace"),
                })
            except subprocess.TimeoutExpired:
                self._json(200, {"exit": -1, "stdout": "", "stderr": "timeout"})
        elif u.path == "/upload":
            path = parse_qs(u.query).get("path", [""])[0]
            if not path.startswith("/"):
                self._send(400, b"need absolute path")
                return
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(body)
            self._json(200, {
                "size": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            })
        else:
            self._send(404, b"no route")


if __name__ == "__main__":
    addr = os.environ.get("AGENT_BIND", "127.0.0.1")
    port = int(os.environ.get("AGENT_PORT", "8901"))
    ThreadingHTTPServer((addr, port), H).serve_forever()
