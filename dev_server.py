"""Local dev server that mirrors Vercel: static files, /api/* functions and the same security headers.
Run: python dev_server.py  ->  http://localhost:8000"""

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from api.analyze import handler as Analyze
from api.speak import handler as Speak

ROOT = os.path.dirname(os.path.abspath(__file__))
ROUTES = {"/api/analyze": Analyze, "/api/speak": Speak}
with open(os.path.join(ROOT, "vercel.json"), encoding="utf-8") as f:
    HEADERS = {h["key"]: h["value"] for h in json.load(f)["headers"][0]["headers"]}
HEADERS.pop("Strict-Transport-Security", None)  # HSTS only makes sense over HTTPS


class Dev(BaseHTTPRequestHandler):
    def end_headers(self):
        for k, v in HEADERS.items():
            self.send_header(k, v)
        super().end_headers()

    def _route(self, method: str):
        h = ROUTES.get(self.path.split("?")[0])
        if h:
            self.__class__ = type("Routed", (h, Dev), {})  # borrow the function's methods, keep headers
            return getattr(h, method)(self)
        if method != "do_GET":
            return self.send_error(404)
        rel = self.path.split("?")[0].lstrip("/") or "index.html"
        path = os.path.realpath(os.path.join(ROOT, rel))
        if (
            not path.startswith(ROOT + os.sep)
            or not os.path.isfile(path)
            or not rel.startswith(("static/", "index.html"))
        ):
            return self.send_error(404)
        with open(path, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header(
            "Content-Type", (mimetypes.guess_type(path)[0] or "application/octet-stream") + "; charset=utf-8"
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._route("do_GET")

    def do_POST(self):
        self._route("do_POST")


if __name__ == "__main__":
    print("Open http://localhost:8000")
    HTTPServer(("", 8000), Dev).serve_forever()
