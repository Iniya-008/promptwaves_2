"""Vercel Python serverless function: POST /api/analyze  (modes: analyze | selftest | ask)."""

import os
import sys
from http.server import BaseHTTPRequestHandler

# Make the project root importable on Vercel and locally.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from desk import validation  # noqa: E402
from desk.httputil import RequestTooLarge, log, read_json, send_json  # noqa: E402
from desk.pipeline import analyze, answer_question, self_test  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        send_json(
            self,
            200,
            {
                "status": "ok",
                "modes": sorted(validation.MODES),
                "usage": "POST {tickers: [...], injected: [...], language: en|ta|hi, mode?}",
            },
        )

    def do_POST(self):
        try:
            req = validation.request(read_json(self))
        except RequestTooLarge as exc:
            return send_json(self, 413, {"error": str(exc)})
        except ValueError as exc:  # includes ValidationError and bad JSON
            return send_json(self, 400, {"error": str(exc)})
        try:
            if req["mode"] == "ask":
                result = answer_question(req["question"], req["context"], req["language"])
            elif req["mode"] == "selftest":
                result = self_test(req["tickers"])
            else:
                result = analyze(req["tickers"], req["injected"], req["language"])
            send_json(self, 200, result)
        except Exception:  # never leak internals to the client
            log.exception("analysis failed")
            send_json(self, 500, {"error": "Analysis failed. Please try again."})
