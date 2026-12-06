# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/), versioning: [SemVer](https://semver.org/).

## [0.1.0] - 2026-12-06

### Added
- Same-domain BFS crawler with robots.txt + crawl-delay support, per-host rate limiting, honest User-Agent.
- BeautifulSoup extraction of clean text, headings, meta tags and JSON-LD (Person/Product/Organization).
- Rule-based extraction of people, products, dates and organisation names.
- Frequency-ranked terminology mining (unigrams/bigrams) with a built-in stopword list.
- Mutation engine: case variants, leetspeak, year/number suffixes, word joins, acronyms, nearby-word combos.
- Dark-themed HTML report with charts.
- Bundled fictional demo site and `crawlx demo` command for a hardware/network-free trial.
- CLI: crawl, extract, wordlist, report, run, demo.
- 27 offline tests, CI, documentation and diagrams.
