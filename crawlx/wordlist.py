"""Turns extracted entities + terminology into a ranked, de-duplicated wordlist file."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .extract.entities import Entities
from .mutate import combine_pairs, mutate_word

_NON_WORD = re.compile(r"[^A-Za-z0-9'-]")


@dataclass
class SourceWord:
    word: str
    source: str  # "person" | "product" | "org" | "term" | "year"
    score: int


@dataclass
class BuildStats:
    base_words: int = 0
    mutated_words: int = 0
    by_source: Counter = field(default_factory=Counter)


def _clean_base(word: str) -> str:
    word = unicodedata.normalize("NFKD", word)
    word = word.encode("ascii", "ignore").decode("ascii")
    word = _NON_WORD.sub("", word).strip("-'")
    return word


def collect_base_words(entities: Entities, term_counts: list[tuple[str, int]]) -> list[SourceWord]:
    seen: dict[str, SourceWord] = {}

    def add(raw: str, source: str, weight: int) -> None:
        word = _clean_base(raw)
        if not word:
            return
        cur = seen.get(word.lower())
        if cur is None or weight > cur.score:
            seen[word.lower()] = SourceWord(word, source, weight)

    for name, count in entities.people.most_common():
        add(name, "person", 30 + count)
        for part in name.split():
            add(part, "person", 20 + count)
    for name, count in entities.products.most_common():
        add(name, "product", 25 + count)
    for name, count in entities.org_names.most_common():
        add(name, "org", 28 + count)
    for year in entities.years:
        add(year, "year", 5)
    for name, count in entities.terms.most_common():
        add(name, "term", 8 + count)
    for term, count in term_counts:
        add(term, "term", count)

    return sorted(seen.values(), key=lambda w: -w.score)


def build_wordlist(
    entities: Entities,
    term_counts: list[tuple[str, int]],
    *,
    mutate_level: str = "basic",  # "none" | "basic" | "full"
    min_len: int = 3,
    max_len: int = 24,
    max_words: int = 50_000,
) -> tuple[list[str], BuildStats]:
    base = collect_base_words(entities, term_counts)
    stats = BuildStats(base_words=len(base))
    for w in base:
        stats.by_source[w.source] += 1

    years = sorted(entities.years, key=lambda y: -entities.years[y])[:8]
    out: dict[str, int] = {}  # word -> best score, preserves highest-ranked source

    def emit(word: str, score: int) -> None:
        if min_len <= len(word) <= max_len and word not in out:
            out[word] = score

    for w in base:
        if mutate_level == "none":
            emit(w.word, w.score)
            continue
        for variant in mutate_word(w.word, years=years, level=mutate_level):
            emit(variant, w.score)
            if len(out) >= max_words:
                break
        if len(out) >= max_words:
            break

    if mutate_level != "none" and len(out) < max_words:
        top_bases = [w.word for w in base[:60]]
        for combo in combine_pairs(top_bases):
            emit(combo, 10)
            if len(out) >= max_words:
                break

    stats.mutated_words = len(out)
    ranked = sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))[:max_words]
    return [w for w, _ in ranked], stats


def write_wordlist(words: list[str], path: str | Path) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for w in words:
            fh.write(w + "\n")
    return len(words)
