# Contributing to CrawlX

Thanks for helping! A few ground rules, since this is a web-crawling/recon tool:

1. **Don't weaken the default safeguards.** robots.txt respect, rate limiting, honest User-Agent identification
   and same-domain scoping are on by default and stay that way. PRs that bypass logins/paywalls/CAPTCHAs,
   spoof browser identities, or add login-bruteforce/credential-stuffing features will be closed.
2. **Tests must not need a real target or the internet.** Use the bundled fictional demo site
   (`crawlx/demo.py`, `docs/demo_site/`) via the `demo_server` pytest fixture. Never commit a real crawl of a
   real site.
3. **Entity extraction is rule-based and auditable on purpose.** If you improve a heuristic, add a test that
   shows the false positive it used to produce and that it no longer does.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make lint test
```

* Style: `ruff check` and `ruff format` (line length 120).
* Add tests for every behaviour change, especially for regex/heuristic changes (add both a positive and a
  negative case).
* Update `README.md`/`docs/` and `CHANGELOG.md` when behaviour changes.
* If you change a diagram, edit the matching `docs/img/*.svg` and run `make docs-images`.

## Pull requests

Keep PRs small and focused, and fill in the PR template including the responsible-use checklist.
