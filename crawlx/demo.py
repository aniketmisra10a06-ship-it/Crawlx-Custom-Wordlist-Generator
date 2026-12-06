"""Serves the bundled fictional demo site on localhost, so the whole pipeline can run with no internet."""

from __future__ import annotations

import contextlib
import http.server
import threading
from pathlib import Path

DEMO_SITE_DIR = Path(__file__).resolve().parent.parent / "docs" / "demo_site"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A002 - silence per-request logging
        pass


@contextlib.contextmanager
def serve_demo_site(directory: Path | None = None, port: int = 0):
    """Context manager yielding the base URL of a temporary local HTTP server."""
    directory = directory or DEMO_SITE_DIR
    handler = lambda *a, **kw: _QuietHandler(*a, directory=str(directory), **kw)  # noqa: E731
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}/index.html"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
