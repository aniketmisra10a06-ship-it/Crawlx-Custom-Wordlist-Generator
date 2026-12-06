"""Frequency-based terminology mining: the words/phrases a site uses unusually often.

This is the CeWL-style half of extraction – it doesn't try to classify anything, it just finds vocabulary
that recurs across the crawl (product codes, internal jargon, acronyms) and ranks it by how distinctive it
is relative to common English, using a small built-in stopword list rather than an external corpus.
"""

from __future__ import annotations

import re
from collections import Counter

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9'’-]{1,}")

_STOPWORDS = frozenset(
    """
    a an the and or but if then else for while with without within into onto from to of in on at by as is
    are was were be been being am do does did doing have has had having will would shall should can could may
    might must this that these those it its it's he she they them his her their our your my me we you i not
    no nor so too very just about above below up down out over under again further once here there when where
    why how all any both each few more most other some such only own same than s t can will just don don't
    should now com www http https html page site pages click here read more learn find out view see
    privacy terms cookie cookies policy copyright rights reserved menu search login sign up home contact us
    about follow share subscribe newsletter email address phone fax toll free skip content navigation
    """.split()
)

_ACRONYM_RE = re.compile(r"\b[A-Z]{2,6}\b")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text)


def term_frequencies(texts: list[str], *, min_len: int = 3, max_len: int = 24) -> Counter:
    """Unigram + bigram counts, stripped of stopwords and punctuation-only noise."""
    counts: Counter = Counter()
    for text in texts:
        tokens = [t for t in tokenize(text)]
        lowered = [t.lower() for t in tokens]
        for tok, low in zip(tokens, lowered, strict=False):
            if low in _STOPWORDS or not (min_len <= len(tok) <= max_len):
                continue
            counts[tok if _ACRONYM_RE.fullmatch(tok) else low] += 1
        for i in range(len(tokens) - 1):
            w1, w2 = lowered[i], lowered[i + 1]
            if w1 in _STOPWORDS or w2 in _STOPWORDS:
                continue
            if len(w1) < min_len or len(w2) < min_len:
                continue
            bigram = f"{tokens[i]} {tokens[i + 1]}"
            if len(bigram) <= max_len + 1:
                counts[bigram] += 1
    return counts


def top_terms(counts: Counter, n: int = 200, min_count: int = 2) -> list[tuple[str, int]]:
    return [(term, c) for term, c in counts.most_common() if c >= min_count][:n]
