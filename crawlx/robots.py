"""Minimal robots.txt handling built on the stdlib parser, plus a per-host rate limiter."""

from __future__ import annotations

import threading
import time
import urllib.robotparser
from urllib.parse import urlsplit


class RobotsCache:
    """Fetches and caches robots.txt per host. Fails open only when told to ignore robots."""

    def __init__(self, session, user_agent: str, ignore: bool = False, timeout: float = 10.0):
        self._session = session
        self._ua = user_agent
        self._ignore = ignore
        self._timeout = timeout
        self._parsers: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._lock = threading.Lock()

    def _get(self, host_root: str) -> urllib.robotparser.RobotFileParser:
        with self._lock:
            rp = self._parsers.get(host_root)
            if rp is not None:
                return rp
            rp = urllib.robotparser.RobotFileParser()
            try:
                resp = self._session.get(host_root + "/robots.txt", timeout=self._timeout)
                if resp.status_code < 400 and resp.text:
                    rp.parse(resp.text.splitlines())
                else:
                    rp.parse([])  # no robots.txt → allow all
            except Exception:  # noqa: BLE001 - network errors shouldn't crash the crawl
                rp.parse([])
            self._parsers[host_root] = rp
            return rp

    def allowed(self, url: str) -> bool:
        if self._ignore:
            return True
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        return self._get(root).can_fetch(self._ua, url)

    def crawl_delay(self, url: str) -> float | None:
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        try:
            return self._get(root).crawl_delay(self._ua)
        except Exception:  # noqa: BLE001
            return None


class RateLimiter:
    """Simple per-host minimum delay between requests."""

    def __init__(self, delay: float):
        self.delay = delay
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, host: str) -> None:
        with self._lock:
            last = self._last.get(host)
            now = time.monotonic()
            if last is not None:
                remaining = self.delay - (now - last)
                if remaining > 0:
                    time.sleep(remaining)
            self._last[host] = time.monotonic()
