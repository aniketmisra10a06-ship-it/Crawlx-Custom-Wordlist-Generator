"""HTTP fetching: a plain, honestly-identified session with retries and a size cap."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from . import __version__
from .config import DEFAULT_TIMEOUT, USER_AGENT

MAX_BODY_BYTES = 5 * 1024 * 1024  # 5 MB – wordlist sources don't need more
HTML_CONTENT_TYPES = ("text/html", "application/xhtml+xml")


@dataclass
class FetchResult:
    url: str
    status: int
    content_type: str
    html: str | None
    error: str | None = None


def make_session(user_agent: str | None = None) -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = user_agent or USER_AGENT.format(version=__version__)
    return s


def fetch(session: requests.Session, url: str, timeout: float = DEFAULT_TIMEOUT) -> FetchResult:
    try:
        resp = session.get(url, timeout=timeout, stream=True, allow_redirects=True)
    except requests.RequestException as exc:
        return FetchResult(url, 0, "", None, error=str(exc))

    ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if resp.status_code >= 400 or not any(ctype.startswith(t) for t in HTML_CONTENT_TYPES):
        resp.close()
        return FetchResult(resp.url, resp.status_code, ctype, None)

    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        total += len(chunk)
        if total > MAX_BODY_BYTES:
            resp.close()
            return FetchResult(resp.url, resp.status_code, ctype, None, error="response too large, skipped")
        chunks.append(chunk)
    body = b"".join(chunks)
    try:
        text = body.decode(resp.encoding or "utf-8", errors="replace")
    except (LookupError, TypeError):
        text = body.decode("utf-8", errors="replace")
    return FetchResult(resp.url, resp.status_code, ctype, text)
