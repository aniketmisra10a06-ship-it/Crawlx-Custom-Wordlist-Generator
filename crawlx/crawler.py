"""Breadth-first, same-domain crawl. Stays polite: robots.txt, per-host delay, hard page/depth caps."""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field
from urllib.parse import urldefrag, urljoin, urlsplit

from bs4 import BeautifulSoup

from .fetcher import fetch, make_session
from .robots import RateLimiter, RobotsCache

_TRACKING_PARAMS = re.compile(r"^(utm_|fbclid|gclid|mc_eid|ref)")
_SKIP_EXT = re.compile(r"\.(jpg|jpeg|png|gif|svg|webp|ico|css|js|woff2?|ttf|eot|pdf|zip|mp4|mp3|avi)$", re.I)


@dataclass
class Page:
    url: str
    status: int
    html: str


@dataclass
class CrawlResult:
    pages: list[Page] = field(default_factory=list)
    visited: int = 0
    skipped_robots: int = 0
    skipped_scope: int = 0
    errors: list[str] = field(default_factory=list)


def normalize_url(url: str) -> str:
    url, _frag = urldefrag(url)
    parts = urlsplit(url)
    query = "&".join(kv for kv in parts.query.split("&") if kv and not _TRACKING_PARAMS.match(kv.split("=")[0]))
    path = parts.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    return f"{parts.scheme}://{parts.netloc.lower()}{path}" + (f"?{query}" if query else "")


def _same_scope(url: str, root_netloc: str, include_subdomains: bool) -> bool:
    netloc = urlsplit(url).netloc.lower()
    if netloc == root_netloc:
        return True
    return include_subdomains and netloc.endswith("." + root_netloc)


def extract_links(base_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        absolute = urljoin(base_url, href)
        if urlsplit(absolute).scheme not in ("http", "https"):
            continue
        if _SKIP_EXT.search(urlsplit(absolute).path):
            continue
        out.append(normalize_url(absolute))
    return out


def crawl(
    start_url: str,
    *,
    max_depth: int = 2,
    max_pages: int = 100,
    delay: float = 0.5,
    timeout: float = 10.0,
    include_subdomains: bool = False,
    ignore_robots: bool = False,
    url_filter: re.Pattern | None = None,
    user_agent: str | None = None,
    on_page=None,
) -> CrawlResult:
    """BFS crawl. `on_page(url, depth)` is called before each fetch, for progress reporting."""
    session = make_session(user_agent)
    robots = RobotsCache(session, session.headers["User-Agent"], ignore=ignore_robots, timeout=timeout)
    limiter = RateLimiter(delay)

    root_netloc = urlsplit(normalize_url(start_url)).netloc.lower()
    start = normalize_url(start_url)
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    seen = {start}
    result = CrawlResult()

    while queue and result.visited < max_pages:
        url, depth = queue.popleft()
        if not _same_scope(url, root_netloc, include_subdomains):
            result.skipped_scope += 1
            continue
        if url_filter and not url_filter.search(url):
            result.skipped_scope += 1
            continue
        if not robots.allowed(url):
            result.skipped_robots += 1
            continue

        if on_page:
            on_page(url, depth)
        limiter.wait(urlsplit(url).netloc)
        fr = fetch(session, url, timeout=timeout)
        result.visited += 1
        if fr.error:
            result.errors.append(f"{url}: {fr.error}")
            continue
        if fr.html is None:
            continue
        result.pages.append(Page(fr.url, fr.status, fr.html))

        if depth >= max_depth:
            continue
        for link in extract_links(fr.url, fr.html):
            if link not in seen:
                seen.add(link)
                queue.append((link, depth + 1))

    return result
