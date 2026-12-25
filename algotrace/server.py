"""A loopback-only standard-library server with small, explicit endpoints."""

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .algorithms import CATALOG, CATEGORIES, MAX_BODY, compare_sorts, run_algorithm

WEB = Path(__file__).with_name("web").resolve()
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/learning.mjs": ("learning.mjs", "text/javascript; charset=utf-8"),
    "/renderers.mjs": ("renderers.mjs", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
REQUEST_TIMEOUT_SECONDS = 10
CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'none'; "
    "form-action 'self'"
)


def _reject_json_constant(token: str):
    raise ValueError(f"Unsupported JSON constant: {token}.")


class Handler(BaseHTTPRequestHandler):
    timeout = REQUEST_TIMEOUT_SECONDS

    def log_message(self, *_):
        pass

    def _reply(self, status, data, content_type="application/json; charset=utf-8", *, send_body=True):
        body = json.dumps(data, ensure_ascii=False).encode() if isinstance(data, (dict, list)) else data
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
            self.send_header("Content-Security-Policy", CSP_POLICY)
            self.end_headers()
            if send_body:
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _allowed(self, *, is_post=False):
        allowed = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != allowed:
            self._reply(403, {"error": "Open the app through its printed 127.0.0.1 address."})
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin != f"http://{allowed}":
            self._reply(403, {"error": "Cross-origin requests are not accepted."})
            return False
        if is_post and self.headers.get("Sec-Fetch-Site") == "cross-site":
            self._reply(403, {"error": "Cross-site POST requests are not accepted."})
            return False
        return True

    def _read_static(self, filename: str) -> bytes | None:
        target = (WEB / filename).resolve()
        if not target.is_relative_to(WEB) or not target.is_file():
            return None
        return target.read_bytes()

    def _handle_read(self, *, send_body=True):
        if not self._allowed():
            return
        path = urlsplit(self.path).path
        if path == "/api/catalog":
            self._reply(200, {key: asdict(value) for key, value in CATALOG.items()}, send_body=send_body)
        elif path == "/api/categories":
            self._reply(200, [{"key": key, "label": label} for key, label in CATEGORIES], send_body=send_body)
        elif path in STATIC:
            filename, mime = STATIC[path]
            content = self._read_static(filename)
            if content is None:
                self._reply(404, {"error": "Not found."}, send_body=send_body)
            else:
                self._reply(200, content, mime, send_body=send_body)
        else:
            self._reply(404, {"error": "Not found."}, send_body=send_body)

    def do_GET(self):
        self._handle_read(send_body=True)

    def do_HEAD(self):
        self._handle_read(send_body=False)

    def do_POST(self):
        if not self._allowed(is_post=True):
            return
        path = urlsplit(self.path).path
        if path not in ("/api/run", "/api/compare"):
            self._reply(404, {"error": "Not found."})
            return
        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            self._reply(501, {"error": "Transfer-Encoding is not supported."})
            return
        if self.headers.get_content_type() != "application/json":
            self._reply(415, {"error": "Send application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.close_connection = True
            self._reply(400, {"error": "Invalid Content-Length header."})
            return
        if not 0 < length <= MAX_BODY:
            self.close_connection = True
            self._reply(413, {"error": f"Request must contain 1–{MAX_BODY} bytes."})
            return
        try:
            raw_body = self.rfile.read(length)
            if len(raw_body) != length:
                self.close_connection = True
                self._reply(400, {"error": "Incomplete request body."})
                return
            payload = json.loads(raw_body, parse_constant=_reject_json_constant)
            if not isinstance(payload, dict):
                raise ValueError("Request must be an object.")
            if path == "/api/run":
                result = run_algorithm(
                    payload.get("algorithm"),
                    payload.get("values"),
                    payload.get("target"),
                    grid=payload.get("grid"),
                    graph=payload.get("graph"),
                    text=payload.get("text"),
                    pattern=payload.get("pattern"),
                    dataset=payload.get("dataset"),
                    params=payload.get("params"),
                )
            else:
                result = {"results": compare_sorts(payload.get("values"))}
            self._reply(200, result)
        except (ValueError, UnicodeDecodeError, RecursionError) as error:
            self._reply(
                400,
                {"error": str(error) if not isinstance(error, RecursionError) else "JSON is nested too deeply."},
            )
        except (TimeoutError, OSError):
            self.close_connection = True
        except Exception as error:
            self.close_connection = True
            self._reply(
                500,
                {"error": f"Unexpected algorithm error ({type(error).__name__}). Try smaller or valid inputs."},
            )


def make_server(port=8765):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.block_on_close = False
    return server
