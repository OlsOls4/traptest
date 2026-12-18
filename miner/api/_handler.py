"""Shared Vercel serverless handler factory.

Each api/<name>.py is a thin file: `handler = make_handler("/v1/tx")`.
The core logic lives in ../verity.py (stdlib only, no dependencies).
Accepts GET query params and POST JSON bodies interchangeably, because
the Telegraph request builder may use either depending on how it reads
the YAML; both are merged with body taking precedence.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from verity import handle_request  # noqa: E402


def make_handler(route):
    class Handler(BaseHTTPRequestHandler):
        def _respond(self, params):
            status, body, headers = handle_request(route, params)
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            qs = parse_qs(urlparse(self.path).query)
            self._respond({k: v[0] for k, v in qs.items()})

        def do_POST(self):
            qs = parse_qs(urlparse(self.path).query)
            params = {k: v[0] for k, v in qs.items()}
            try:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                if raw:
                    body = json.loads(raw.decode("utf-8", "replace"))
                    if isinstance(body, dict):
                        params.update(body)
            except Exception:
                pass
            self._respond(params)

        def log_message(self, *args):
            pass

    return Handler
