"""Rule-based entity extraction: names, products, dates, organisation info.

No ML model is bundled (keeps the tool dependency-light and auditable); instead this leans on structured data
(JSON-LD, meta tags) where sites provide it, and on conservative regex heuristics elsewhere. Every heuristic
over-generates a little by design – the mutation/scoring stage in `wordlist.py` is what turns "candidates"
into a usable, ranked list, so false positives here are cheap.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from . import Document, clean_text

# A short stoplist of common sentence-initial / UI words that would otherwise look like proper nouns.
_STOP_CAPS = {
    "the",
    "a",
    "an",
    "this",
    "that",
    "these",
    "those",
    "home",
    "about",
    "contact",
    "login",
    "sign",
    "search",
    "menu",
    "skip",
    "read",
    "learn",
    "click",
    "more",
    "all",
    "our",
    "we",
    "you",
    "your",
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}

_NAME_RE = re.compile(r"\b([A-Z][a-z]+(?:[-'][A-Z][a-z]+)?(?:\s+[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?){1,2})\b")
_NAME_CONTEXT_RE = re.compile(
    r"(?i:by|author|written by|posted by|CEO|founder|co-founder|director|manager|dr\.?|prof\.?)\s*:?\s+"
    r"([A-Z][a-zA-Z-]+(?:\s+[A-Z][a-zA-Z-]+){0,1})"
)

_DATE_PATTERNS = [
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
    re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b", re.IGNORECASE),
]
_YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
_PRICE_CUE = re.compile(r"[$€£]\s?\d|\b(?:USD|EUR|GBP|price|buy now|add to cart|in stock|SKU)\b", re.IGNORECASE)


@dataclass
class Entities:
    people: Counter = field(default_factory=Counter)
    products: Counter = field(default_factory=Counter)
    dates: set = field(default_factory=set)
    years: Counter = field(default_factory=Counter)
    org_names: Counter = field(default_factory=Counter)
    terms: Counter = field(default_factory=Counter)  # proper-noun-ish phrases not otherwise classified


def _is_plausible_name(phrase: str) -> bool:
    words = phrase.split()
    if not (2 <= len(words) <= 3):
        return False
    if any(w.lower() in _STOP_CAPS for w in words):
        return False
    return all(len(w) >= 2 for w in words)


def _jsonld_strings(blocks: list[dict], *types: str, field_name: str = "name") -> list[str]:
    out = []
    for block in blocks:
        t = block.get("@type")
        types_present = {t} if isinstance(t, str) else set(t or [])
        if types and not (types_present & set(types)):
            continue
        val = block.get(field_name)
        if isinstance(val, str) and val.strip():
            out.append(clean_text(val))
    return out


def extract(doc: Document) -> Entities:
    ent = Entities()
    text = doc.full_text
    # Name-sweeping regexes run per logical segment (title / heading / paragraph) rather than on the whole
    # page joined into one string, so a heading can't run on into the next paragraph and produce a bogus
    # "name" that straddles a sentence boundary.
    segments = [doc.title, *doc.headings, *doc.paragraphs]

    # --- organisation name: structured data first, then meta tags, then <title> tail
    for name in _jsonld_strings(doc.jsonld, "Organization", "Corporation", "LocalBusiness", "WebSite"):
        ent.org_names[name] += 3
    for key in ("og:site_name", "application-name", "twitter:site"):
        if doc.meta.get(key):
            ent.org_names[doc.meta[key].lstrip("@")] += 2
    if " - " in doc.title or " | " in doc.title:
        tail = re.split(r"\s[-|]\s", doc.title)[-1].strip()
        if 2 <= len(tail) <= 40:
            ent.org_names[tail] += 1

    # --- people: JSON-LD Person, "by <Name>" context cues, then generic capitalised-phrase sweep
    for name in _jsonld_strings(doc.jsonld, "Person"):
        if _is_plausible_name(name):
            ent.people[name] += 3
    for seg in segments:
        for m in _NAME_CONTEXT_RE.finditer(seg):
            name = m.group(1).strip()
            if _is_plausible_name(name):
                ent.people[name] += 2
    for name in doc.meta.get("author", "").split(","):
        name = name.strip()
        if _is_plausible_name(name):
            ent.people[name] += 2

    # --- products: JSON-LD Product/Offer, headings near a price cue, generic capitalised phrases elsewhere
    for name in _jsonld_strings(doc.jsonld, "Product"):
        ent.products[name] += 3
    known_orgs = set(ent.org_names)
    for heading in doc.headings:
        if _PRICE_CUE.search(heading) or any(_PRICE_CUE.search(p) for p in doc.paragraphs[:3]):
            for phrase in _NAME_RE.findall(heading):
                if phrase not in known_orgs:
                    ent.products[phrase] += 2

    # --- dates
    for pattern in _DATE_PATTERNS:
        for m in pattern.finditer(text):
            ent.dates.add(m.group(0))
    for m in _YEAR_RE.finditer(text):
        ent.years[m.group(0)] += 1
    for meta_key in ("article:published_time", "article:modified_time", "og:updated_time"):
        if doc.meta.get(meta_key):
            ent.dates.add(doc.meta[meta_key][:10])

    # --- everything else that looks like a proper noun (becomes "terminology" candidates)
    already = {p for p, _ in ent.people.items()} | {p for p, _ in ent.products.items()}
    for seg in segments:
        for m in _NAME_RE.finditer(seg):
            phrase = m.group(1)
            if phrase in already or not _is_plausible_name(phrase):
                continue
            ent.terms[phrase] += 1

    return ent


def merge(target: Entities, other: Entities) -> None:
    target.people.update(other.people)
    target.products.update(other.products)
    target.dates |= other.dates
    target.years.update(other.years)
    target.org_names.update(other.org_names)
    target.terms.update(other.terms)
