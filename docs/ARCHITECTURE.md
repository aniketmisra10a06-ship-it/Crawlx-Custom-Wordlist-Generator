# Architecture

![architecture](img/architecture.png)

## Modules

| Module | Responsibility |
|---|---|
| `crawler.py` | `normalize_url` (strips fragments/tracking params, canonicalises trailing slash), `extract_links` (resolves and filters `<a href>`), `crawl` (BFS with scope/robots/rate-limit checks). |
| `fetcher.py` | `make_session` (honest User-Agent), `fetch` (size-capped, content-type-checked GET). |
| `robots.py` | `RobotsCache` (per-host robots.txt, fails open only with `--ignore-robots`), `RateLimiter` (per-host minimum delay). |
| `extract/__init__.py` | `parse`: HTML → `Document` (title, headings, paragraphs, meta, JSON-LD, anchor/alt text). JSON-LD is pulled out *before* `<script>` tags are stripped for text cleaning. |
| `extract/entities.py` | `extract`: people/products/dates/org names, combining JSON-LD with regex heuristics run per text segment (not on one joined string, to avoid cross-sentence bleed). |
| `extract/keywords.py` | `term_frequencies`/`top_terms`: unigram+bigram frequency mining with a built-in stopword list. |
| `mutate.py` | `case_variants`, `leetspeak`, `join_words`, `mutate_word`, `combine_pairs`. |
| `wordlist.py` | `collect_base_words` (merges all entity sources + keyword terms, scored, case-insensitive dedupe), `build_wordlist` (applies mutation + length/size limits), `write_wordlist`. |
| `pipeline.py` | `run` (crawl → extract → wordlist in one call) plus JSON (de)serialisation for the step-by-step CLI. |
| `report.py` | Dark-themed HTML + matplotlib charts, `html.escape`d throughout. |
| `demo.py` | Serves `docs/demo_site/` on localhost via `http.server`, for offline trials and tests. |

## Design decisions

* **Rule-based, not ML-based extraction.** Every match traces back to a specific regex or JSON-LD field —
  auditable, dependency-light, and the heuristics over-generate on purpose (cheap false positives; the scoring
  stage in `wordlist.py` is what ranks candidates by how likely they are to matter).
* **JSON-LD before script-stripping.** `parse()` must pull `<script type="application/ld+json">` blocks out
  before stripping `<script>` tags for text cleaning, or structured data is silently lost (a real bug caught by
  `tests/test_extract.py::test_parse_extracts_title_headings_meta_jsonld`).
* **Per-segment regex sweeps.** Name/entity regexes run over `[title, *headings, *paragraphs]` individually,
  not over one joined string — otherwise a heading can run on into the next paragraph and produce a name that
  straddles a sentence boundary (see `tests/test_extract.py::test_context_regex_does_not_swallow_trailing_lowercase_word`).
* **Scope enforcement lives in `crawl()`, not `extract_links()`.** Link extraction returns every absolute link
  it finds; the crawler alone decides what's in scope, so the two concerns stay testable independently.
* **Hardware/network-free testing.** The bundled demo site + `http.server` let the whole pipeline — crawl,
  extract, mutate, report — run in CI with no real target.
