"""
Capture webhook for a private personal-AI pipeline.

One job: accept an authenticated POST and append the thought to captures.jsonl:

    {"ts": <UTC ISO8601>, "text": <thought>, "src": "webhook"}

Design notes (the point of the starter):
- Stdlib only — no framework needed for a single endpoint, and nothing extra
  to keep patched on a small always-on box.
- Binds to 127.0.0.1 by default (default-deny): the listener is NOT exposed to
  the internet directly. Put an HTTPS reverse proxy (e.g. Caddy) in front of it
  and let that be the only thing on a public port. See README.
- Token auth with a constant-time compare, so a wrong token leaks no timing.
- The capture file is the source of truth; this process only ever appends.

Config (.env):
    CAPTURE_TOKEN   — required; a long random secret the client must send
    CAPTURE_HOST    — optional, default 127.0.0.1
    CAPTURE_PORT    — optional, default 8088
"""

import os
import hmac
import json
import logging
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dotenv import load_dotenv

load_dotenv()

HERE = os.path.dirname(os.path.abspath(__file__))
CAPTURES_PATH = os.path.join(HERE, "captures.jsonl")

TOKEN = os.environ.get("CAPTURE_TOKEN")
HOST = os.environ.get("CAPTURE_HOST", "127.0.0.1")
PORT = int(os.environ.get("CAPTURE_PORT", "8088"))
MAX_BODY = 64 * 1024  # 64 KB ceiling — a captured thought is never this big

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
log = logging.getLogger("capture-webhook")


def _append(text: str):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "text": text,
        "src": "webhook",
    }
    # A single-line append under O_APPEND is atomic for small writes on Linux,
    # so this stays safe even if another process writes the same file.
    with open(CAPTURES_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _bearer(headers) -> str:
    raw = headers.get("Authorization", "")
    return raw[7:].strip() if raw.lower().startswith("bearer ") else ""


class Handler(BaseHTTPRequestHandler):
    server_version = "capture-webhook/1"

    def _send(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.rstrip("/") != "/capture":
            self._send(404, {"error": "not found"})
            return

        # Auth: constant-time compare so a wrong token leaks no timing signal.
        supplied = _bearer(self.headers)
        if not TOKEN or not supplied or not hmac.compare_digest(supplied, TOKEN):
            log.warning("rejected: bad or missing token")
            self._send(401, {"error": "unauthorized"})
            return

        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > MAX_BODY:
            self._send(400, {"error": "bad length"})
            return
        raw = self.rfile.read(length)

        # Prefer JSON {"text": "..."}; fall back to plain-text body.
        text = ""
        ctype = self.headers.get("Content-Type", "")
        if "application/json" in ctype:
            try:
                text = (json.loads(raw.decode("utf-8")).get("text") or "").strip()
            except (ValueError, AttributeError):
                self._send(400, {"error": "bad json"})
                return
        else:
            text = raw.decode("utf-8", "replace").strip()

        if not text:
            self._send(400, {"error": "empty"})
            return

        _append(text)
        log.info(f"captured ({len(text)} chars)")
        self._send(200, {"status": "captured"})

    def do_GET(self):
        # Cheap health check (no token): confirms the listener is up.
        if self.path.rstrip("/") == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass  # silence default per-request stderr noise


def main():
    if not TOKEN:
        raise SystemExit("CAPTURE_TOKEN missing from .env — refusing to start.")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    log.info(f"capture webhook listening on {HOST}:{PORT} (POST /capture)")
    server.serve_forever()


if __name__ == "__main__":
    main()
