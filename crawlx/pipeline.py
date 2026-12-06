"""Glues crawl -> extract -> wordlist into one call, and (de)serialises intermediate JSON."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from .crawler import CrawlResult, Page, crawl
from .extract import parse
from .extract.entities import Entities, extract, merge
from .extract.keywords import term_frequencies, top_terms
from .wordlist import BuildStats, build_wordlist


@dataclass
class PipelineResult:
    pages: list[Page]
    crawl_stats: dict
    entities: Entities
    term_counts: list[tuple[str, int]]
    words: list[str]
    build_stats: BuildStats


def extract_all(pages: list[Page]) -> tuple[Entities, list[tuple[str, int]]]:
    all_entities = Entities()
    texts: list[str] = []
    for page in pages:
        doc = parse(page.url, page.html)
        merge(all_entities, extract(doc))
        texts.append(doc.full_text)
    counts = term_frequencies(texts)
    return all_entities, top_terms(counts)


def run(
    start_url: str,
    *,
    max_depth: int = 2,
    max_pages: int = 100,
    delay: float = 0.5,
    include_subdomains: bool = False,
    ignore_robots: bool = False,
    mutate_level: str = "basic",
    min_len: int = 3,
    max_len: int = 24,
    max_words: int = 50_000,
    on_page=None,
) -> PipelineResult:
    cr: CrawlResult = crawl(
        start_url,
        max_depth=max_depth,
        max_pages=max_pages,
        delay=delay,
        include_subdomains=include_subdomains,
        ignore_robots=ignore_robots,
        on_page=on_page,
    )
    entities, term_counts = extract_all(cr.pages)
    words, stats = build_wordlist(
        entities, term_counts, mutate_level=mutate_level, min_len=min_len, max_len=max_len, max_words=max_words
    )
    crawl_stats = {
        "visited": cr.visited,
        "skipped_robots": cr.skipped_robots,
        "skipped_scope": cr.skipped_scope,
        "errors": cr.errors,
        "pages": len(cr.pages),
    }
    return PipelineResult(cr.pages, crawl_stats, entities, term_counts, words, stats)


# ---------------------------------------------------------------- (de)serialisation for the multi-step CLI
def save_pages(pages: list[Page], crawl_stats: dict, path: str | Path) -> None:
    data = {"crawl_stats": crawl_stats, "pages": [asdict(p) for p in pages]}
    Path(path).write_text(json.dumps(data), encoding="utf-8")


def load_pages(path: str | Path) -> tuple[list[Page], dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    pages = [Page(**p) for p in data["pages"]]
    return pages, data.get("crawl_stats", {})


def save_entities(entities: Entities, term_counts: list[tuple[str, int]], path: str | Path) -> None:
    data = {
        "people": dict(entities.people),
        "products": dict(entities.products),
        "dates": sorted(entities.dates),
        "years": dict(entities.years),
        "org_names": dict(entities.org_names),
        "terms": dict(entities.terms),
        "term_counts": term_counts,
    }
    Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def load_entities(path: str | Path) -> tuple[Entities, list[tuple[str, int]]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ent = Entities(
        people=Counter(data.get("people", {})),
        products=Counter(data.get("products", {})),
        dates=set(data.get("dates", [])),
        years=Counter(data.get("years", {})),
        org_names=Counter(data.get("org_names", {})),
        terms=Counter(data.get("terms", {})),
    )
    term_counts = [tuple(x) for x in data.get("term_counts", [])]
    return ent, term_counts
