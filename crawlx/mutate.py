"""Mutation rules that turn clean base words into password-list-style variants (CeWL/CUPP-style)."""

from __future__ import annotations

import re

_LEET = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5"})
_SPLIT_RE = re.compile(r"[\s_/]+")
_SUFFIXES_BASIC = ("", "1", "123", "!", "01")
_SUFFIXES_FULL = ("", "1", "12", "123", "1234", "01", "007", "!", "!!", "@", "#", "2024", "2025", "2026")


def case_variants(word: str) -> set[str]:
    return {word, word.lower(), word.upper(), word.capitalize()}


def leetspeak(word: str) -> str:
    return word.lower().translate(_LEET)


def join_words(phrase: str) -> list[str]:
    """A multi-word phrase ("Acme Corp") becomes several single-token joins."""
    parts = [p for p in _SPLIT_RE.split(phrase) if p]
    if len(parts) < 2:
        return [phrase] if phrase else []
    return [
        "".join(parts),
        "".join(p.capitalize() for p in parts),
        "_".join(parts),
        "-".join(parts),
        "".join(p[0] for p in parts),  # initials / acronym, e.g. "Acme Corp" -> "AC"
    ]


def mutate_word(word: str, *, years: list[str] | None = None, level: str = "basic") -> set[str]:
    """Expand one base word into its case/leet/suffix variants."""
    if not word:
        return set()
    bases = set()
    for joined in join_words(word) or [word]:
        bases |= case_variants(joined)
        if level == "full":
            bases.add(leetspeak(joined))

    suffixes = list(_SUFFIXES_BASIC if level == "basic" else _SUFFIXES_FULL)
    if years:
        suffixes += years + [y[-2:] for y in years]

    out = set()
    for base in bases:
        for suf in suffixes:
            out.add(base + suf)
    return out


def combine_pairs(words: list[str], limit: int = 500) -> set[str]:
    """A handful of two-word combinations (e.g. a person's name + the org name)."""
    out = set()
    for i, a in enumerate(words):
        for b in words[i + 1 : i + 4]:  # only nearby pairs, to keep this from exploding
            out.add(a + b)
            out.add(b + a)
            if len(out) >= limit:
                return out
    return out
