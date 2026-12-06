"""Extraction: raw HTML -> a Document of clean text, headings, metadata and JSON-LD blocks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

_STRIP_TAGS = ("script", "style", "noscript", "template", "svg")
_CTRL = re.compile("[\x00-\x1f\x7f-\x9f​-‏‪-‮]")
_WS = re.compile(r"[ \t ]+")


def clean_text(s: str) -> str:
    s = _CTRL.sub(" ", s)
    s = _WS.sub(" ", s)
    return s.strip()


@dataclass
class Document:
    url: str
    title: str = ""
    headings: list[str] = field(default_factory=list)
    paragraphs: list[str] = field(default_factory=list)
    meta: dict[str, str] = field(default_factory=dict)
    jsonld: list[dict] = field(default_factory=list)
    anchor_texts: list[str] = field(default_factory=list)
    alt_texts: list[str] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return " ".join([self.title, *self.headings, *self.paragraphs])


def _jsonld_blocks(soup: BeautifulSoup) -> list[dict]:
    blocks = []
    for tag in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or "")
        except (ValueError, TypeError):
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict):
                blocks.append(item)
            elif isinstance(item, list):
                blocks.extend(x for x in item if isinstance(x, dict))
    return blocks


def parse(url: str, html: str, max_len: int = 2_000_000) -> Document:
    soup = BeautifulSoup(html[:max_len], "html.parser")
    jsonld = _jsonld_blocks(soup)  # must run before scripts are stripped below
    for tag in soup.find_all(_STRIP_TAGS):
        tag.decompose()

    title = clean_text(soup.title.get_text()) if soup.title else ""
    headings = [clean_text(h.get_text(" ")) for h in soup.find_all(re.compile(r"^h[1-4]$"))]
    headings = [h for h in headings if h]

    paragraphs = []
    for tag in soup.find_all(["p", "li", "td", "blockquote", "figcaption"]):
        t = clean_text(tag.get_text(" "))
        if len(t) >= 2:
            paragraphs.append(t)

    meta: dict[str, str] = {}
    for tag in soup.find_all("meta"):
        key = tag.get("property") or tag.get("name")
        content = tag.get("content")
        if key and content:
            meta[key.lower()] = clean_text(content)

    anchor_texts = [clean_text(a.get_text(" ")) for a in soup.find_all("a") if clean_text(a.get_text(" "))]
    alt_texts = [clean_text(img["alt"]) for img in soup.find_all("img", alt=True) if clean_text(img.get("alt", ""))]

    return Document(
        url=url,
        title=title,
        headings=headings,
        paragraphs=paragraphs,
        meta=meta,
        jsonld=jsonld,
        anchor_texts=anchor_texts,
        alt_texts=alt_texts,
    )
