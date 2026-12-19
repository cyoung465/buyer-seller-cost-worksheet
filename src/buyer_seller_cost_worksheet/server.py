"""Local-only HTTP server for the browser interface."""

from __future__ import annotations

import argparse
import json
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast

from .calculations import calculate_estimate


WEB_ROOT = Path(__file__).with_name("web")
MAX_REQUEST_BYTES = 64 * 1024


class EstimateRequestHandler(SimpleHTTPRequestHandler):
    """Serve the static app and calculate estimates without storing submissions."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; img-src 'self' data:; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'",
        )
        super().end_headers()

    def do_POST(self) -> None:
        if self.path != "/api/estimate":
            self.send_error(404, "Not found")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid request length."})
            return
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Estimate request is empty or too large."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length))
            result = calculate_estimate(payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "Request must contain valid JSON."})
            return
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return

        self._send_json(200, result)

    def _send_json(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args: Any) -> None:
        # Keep the console focused on startup/shutdown; form values are never logged.
        if self.command != "POST":
            super().log_message(format, *args)


class LocalThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(port: int = 8765) -> LocalThreadingHTTPServer:
    if not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535.")
    return LocalThreadingHTTPServer(
        ("127.0.0.1", port),
        partial(EstimateRequestHandler),
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Open the local cost estimate app.")
    parser.add_argument("--port", type=int, default=8765, help="local web port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser automatically")
    args = parser.parse_args(argv)

    try:
        server = create_server(args.port)
    except OSError as error:
        parser.error(f"Could not start the local app: {error}")
    except ValueError as error:
        parser.error(str(error))

    address, port = cast(tuple[str, int], server.server_address)
    url = f"http://{address}:{port}/"
    print(f"Cost estimate app running at {url}")
    print("Only this computer can connect. Press Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping cost estimate app.")
    finally:
        server.server_close()
