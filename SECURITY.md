# Security policy

## Supported versions

The latest release on `main` receives fixes.

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub's *Report a vulnerability* (Security → Advisories) on this
repository, or email `security@YOUR-DOMAIN.example`. Expect an acknowledgement within 5 working days.

Areas of particular interest: SSRF or scope-escape in the crawler (following redirects/links outside the
intended domain), ReDoS in the extraction regexes, HTML/JSON injection into the report, path traversal via
crawled URLs when writing files, and any way to make the tool ignore robots.txt or misrepresent its
User-Agent without the user explicitly asking for that.

## Hardening notes

* The crawler caps response size, depth and page count, and validates scheme/extension before following a link.
* Report output is HTML-escaped (`html.escape`) everywhere user-influenced text is rendered.
* JSON-LD is parsed defensively (`json.loads` wrapped, non-dict/list items skipped).
* The tool never executes JavaScript or downloads/executes arbitrary files from a target site.
