"""Thin stdlib HTTP server.

GET /health, POST /ask {"question": "..."},
GET /widget.js and GET /demo.html (whitelisted static files only —
no directory serving, so path traversal has nothing to traverse to).
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .core import Index

STATIC_DIR = Path(__file__).parent / "static"
STATIC_ROUTES = {
    "/widget.js": ("widget.js", "text/javascript; charset=utf-8"),
    "/demo.html": ("demo.html", "text/html; charset=utf-8"),
}


def make_server(index: Index, host: str = "127.0.0.1", port: int = 8000) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_static(self, filename: str, content_type: str) -> None:
            # Whitelist lookup only; the request path never touches the
            # filesystem, so ../ tricks cannot escape STATIC_DIR.
            path = (STATIC_DIR / filename).resolve()
            if STATIC_DIR.resolve() not in path.parents or not path.is_file():
                self._send(404, {"error": "not found"})
                return
            body = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            route = urlsplit(self.path).path
            if route == "/health":
                self._send(200, {"status": "ok", "chunks": len(index.chunks)})
            elif route in STATIC_ROUTES:
                filename, content_type = STATIC_ROUTES[route]
                self._send_static(filename, content_type)
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self) -> None:
            if urlsplit(self.path).path != "/ask":
                self._send(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
                question = str(data.get("question", "")).strip()
            except (ValueError, json.JSONDecodeError):
                self._send(400, {"error": "invalid JSON"})
                return
            if not question:
                self._send(400, {"error": "question is required"})
                return
            self._send(200, index.ask(question))

        def log_message(self, *args) -> None:  # keep stdout clean
            pass

    return HTTPServer((host, port), Handler)


def serve(index_path: Path, host: str, port: int) -> None:
    server = make_server(Index.load(index_path), host, port)
    print(f"rag-bot listening on http://{host}:{port} (Ctrl+C to stop)")
    print(f"demo page: http://{host}:{port}/demo.html")
    server.serve_forever()
