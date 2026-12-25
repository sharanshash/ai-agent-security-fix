"""Serve the Red Team Arena as one web page on your own computer.

    python -m arena            then open the address it prints

Only the standard library is used, nothing to install. The server listens on
127.0.0.1, so only this computer can reach it, and it refuses requests whose
Host header is not local.
"""

from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant.crm import ACCOUNTS

from .engine import run_attack
from .presets import PRESETS
from .scorecard import build_scorecard

HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_BODY = 100_000
PAGE = Path(__file__).with_name("index.html")
LOCAL_NAMES = {"127.0.0.1", "localhost"}

# The page has its own inline style and script and talks only to this server.
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # keep the terminal quiet
        pass

    def send_body(self, status, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_body(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def host_is_local(self):
        return self.headers.get("Host", "").rsplit(":", 1)[0] in LOCAL_NAMES

    def do_GET(self):
        if not self.host_is_local():
            return self.send_json(403, {"error": "local requests only"})
        if self.path.split("?")[0] == "/":
            return self.send_body(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/scorecard":
            return self.send_json(200, build_scorecard())
        if self.path == "/api/setup":
            customers = [{"id": a["id"], "company": a["company"]} for a in ACCOUNTS.values()]
            return self.send_json(200, {"presets": PRESETS, "customers": customers})
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send_json(400, {"error": "bad request"})
        if length < 0:
            return self.send_json(400, {"error": "bad request"})
        if length > MAX_BODY:
            self.close_connection = True  # we will not read this much
            return self.send_json(413, {"error": "that attack is too long"})
        raw = self.rfile.read(length)  # read it first so the reply is never cut off
        if not self.host_is_local():
            return self.send_json(403, {"error": "local requests only"})
        if self.path != "/api/attack":
            return self.send_json(404, {"error": "not found"})
        try:
            data = json.loads(raw or b"{}")
            if not isinstance(data, dict):
                raise ValueError("expected an object")
            lead = data.get("lead")
            if lead is not None and not isinstance(lead, dict):
                raise ValueError("lead must be an object")
            report = run_attack(
                data.get("message", ""),
                data.get("customer_id"),
                lead,
                data.get("person_says_yes") is True,
            )
        except (ValueError, json.JSONDecodeError) as problem:
            return self.send_json(400, {"error": str(problem)})
        self.send_json(200, report)


def make_server(port: int = 0) -> ThreadingHTTPServer:
    """A server on this computer only. Port 0 picks a free port (used by the tests)."""
    return ThreadingHTTPServer((HOST, port), Handler)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    try:
        server = make_server(port)
    except OSError:
        server = make_server(0)  # that port is busy, take any free one
    url = f"http://{HOST}:{server.server_address[1]}/"
    print(f"Red Team Arena is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
