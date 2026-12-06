"""Defaults, paths and the responsible-use notice (mirrors the acknowledgement pattern used across these tools)."""

from __future__ import annotations

import os
from pathlib import Path

HOME = Path(os.environ.get("CRAWLX_HOME", Path.home() / ".crawlx"))
ACK_PATH = HOME / "acknowledged"

USER_AGENT = "CrawlX/{version} (+https://github.com/YOUR-USERNAME/crawlx; wordlist research bot)"

DEFAULT_DEPTH = 2
DEFAULT_MAX_PAGES = 100
DEFAULT_DELAY = 0.5  # seconds between requests to the same host
DEFAULT_TIMEOUT = 10
DEFAULT_MIN_WORD_LEN = 3
DEFAULT_MAX_WORD_LEN = 24

NOTICE = """
┌─────────────────────────────────────────────────────────────────────────┐
│  CrawlX – targeted wordlist generator                                   │
│                                                                           │
│  Only crawl sites you own or are explicitly authorised to test.          │
│  CrawlX identifies itself with a real User-Agent and respects           │
│  robots.txt by default. It fetches only pages the site serves to any    │
│  visitor – it does not bypass logins, paywalls or rate limits.          │
│                                                                           │
│  Wordlists are commonly used in authorised password-strength testing.   │
│  Using them against accounts you do not own or lack permission to       │
│  test may be illegal in your jurisdiction (e.g. computer-misuse laws).  │
│  You are responsible for how you use this tool and its output.         │
└─────────────────────────────────────────────────────────────────────────┘
"""


def acknowledged() -> bool:
    return ACK_PATH.exists()


def acknowledge() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    ACK_PATH.write_text("acknowledged\n", encoding="utf-8")
