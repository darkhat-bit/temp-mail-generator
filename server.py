"""Local static server + CORS proxy for Temp Mail Generator.

Serves `nilesh temp mail .html` and proxies `/api/mailtm/*` and `/api/tempmail/*`
to their upstream REST APIs so browser requests from localhost work without CORS errors.
Run: python server.py [port]
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen
import json
import mimetypes
import sys

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_HTML = "nilesh temp mail .html"
DEFAULT_PORT = 8765
UPSTREAM_TIMEOUT = 15

PROXY_TARGETS = {
    "/api/mailtm": "https://api.mail.tm",
    "/api/tempmail": "https://api.internal.temp-mail.io/api/v3",
}


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class JarvisMailHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        # Keep terminal logs concise and readable
        sys.stderr.write(f"[server] {self.address_string()} - {format % args}\n")

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, Accept")
        self.send_header("Access-Control-Expose-Headers", "Retry-After, Content-Type")

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _match_proxy_target(self, path: str) -> tuple[str, str] | None:
        for prefix, base_url in PROXY_TARGETS.items():
            if path == prefix or path.startswith(prefix + "/"):
                remainder = path[len(prefix):] or "/"
                return base_url, remainder
        return None

    def _handle_proxy(self, method: str) -> None:
        parsed = urlsplit(self.path)
        matched = self._match_proxy_target(parsed.path)
        if not matched:
            self._send_json(404, {"error": "Unknown API proxy route"})
            return

        base_url, remainder = matched
        target_url = f"{base_url}{remainder}"
        if parsed.query:
            target_url = f"{target_url}?{parsed.query}"

        content_length = int(self.headers.get("Content-Length") or 0)
        req_body = self.rfile.read(content_length) if content_length > 0 else None

        forward_headers = {
            "Accept": self.headers.get("Accept") or "application/ld+json, application/json",
            "User-Agent": "JarvisMailLocalProxy/1.0",
        }
        if self.headers.get("Content-Type"):
            forward_headers["Content-Type"] = self.headers["Content-Type"]
        if self.headers.get("Authorization"):
            forward_headers["Authorization"] = self.headers["Authorization"]

        req = Request(target_url, data=req_body, headers=forward_headers, method=method)

        try:
            with urlopen(req, timeout=UPSTREAM_TIMEOUT) as resp:
                resp_body = resp.read()
                self._relay_response(resp.status, resp.headers, resp_body)
        except HTTPError as err:
            resp_body = err.read()
            self._relay_response(err.code, err.headers, resp_body)
        except (URLError, TimeoutError, OSError) as err:
            self._send_json(502, {"error": f"Upstream request failed: {err}"})

    def _relay_response(self, status: int, headers, body: bytes) -> None:
        self.send_response(status)
        self._send_cors_headers()
        content_type = headers.get("Content-Type") or "application/json; charset=utf-8"
        self.send_header("Content-Type", content_type)
        if headers.get("Retry-After"):
            self.send_header("Retry-After", headers["Retry-After"])
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def _serve_static(self) -> None:
        parsed = urlsplit(self.path)
        rel_path = unquote(parsed.path).lstrip("/")
        if not rel_path:
            rel_path = DEFAULT_HTML

        candidate = (BASE_DIR / rel_path).resolve()
        if not candidate.is_relative_to(BASE_DIR) or not candidate.is_file():
            self._send_json(404, {"error": "File not found"})
            return

        data = candidate.read_bytes()
        if candidate.suffix.lower() == ".svg":
            content_type = "image/svg+xml; charset=utf-8"
        else:
            mime_type, _ = mimetypes.guess_type(str(candidate))
            content_type = f"{mime_type or 'application/octet-stream'}; charset=utf-8"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        if parsed.path == "/api/health":
            self._send_json(200, {"ok": True, "proxies": list(PROXY_TARGETS.keys())})
            return
        if self._match_proxy_target(parsed.path):
            self._handle_proxy("GET")
            return
        self._serve_static()

    def do_HEAD(self) -> None:
        self._serve_static()

    def do_POST(self) -> None:
        self._handle_proxy("POST")

    def do_PUT(self) -> None:
        self._handle_proxy("PUT")

    def do_PATCH(self) -> None:
        self._handle_proxy("PATCH")

    def do_DELETE(self) -> None:
        self._handle_proxy("DELETE")


def main() -> None:
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        port = int(sys.argv[1])

    server = ReusableThreadingHTTPServer(("127.0.0.1", port), JarvisMailHandler)
    print(f"Temp Mail Generator server running at http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
