<p align="center"><img src="docs/img/hero.png" alt="CrawlX – a targeted wordlist generator built from a site's own words" width="100%"></p>

<p align="center">
<a href="https://github.com/YOUR-USERNAME/crawlx/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/YOUR-USERNAME/crawlx/actions/workflows/ci.yml/badge.svg"></a>
<img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white">
<img alt="License" src="https://img.shields.io/badge/license-MIT-2dd4bf">
<img alt="Responsible use" src="https://img.shields.io/badge/use-authorised%20targets%20only-fbbf24">
</p>

# CrawlX

**CrawlX crawls a website and builds a wordlist out of its own vocabulary** — the names, products, dates and in-house terminology it actually uses — instead of guessing from a generic dictionary. It's the same idea behind well-known tools like [CeWL](https://github.com/digininja/CeWL), built with Python, [Requests](https://requests.readthedocs.io/) and [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/), with a mutation engine on top to turn plain words into realistic password-list-style candidates.

Wordlists like this are used in **authorised** password-strength testing and social-engineering-awareness exercises: an organisation's own name, product lines, founding year and staff names are exactly what a weak, memorable password tends to be built from.

> ⚠️ **Only run CrawlX against sites you own or are explicitly authorised to test.** See [Responsible use](#-responsible-use--legal) before you point it at anything.

> **Try it right now – no target site or network access needed:**
> ```bash
> pip install -e .
> crawlx demo --out demo-output/
> ```
> This spins up the bundled fictional site ("Nimbus Forge", a fake kiln-maker) on localhost, crawls it, and writes a wordlist + HTML report to `demo-output/`.

---

## Table of contents

1. [What you get](#-what-you-get)
2. [How it works](#-how-it-works) – pipeline · staying in scope · mutation engine
3. [Install](#-install)
4. [Usage](#-usage)
5. [Output](#-output)
6. [What CrawlX extracts](#-what-crawlx-extracts)
7. [Responsible use & legal](#-responsible-use--legal)
8. [Limitations](#-limitations)
9. [Project layout](#-project-layout) · [Development](#-development) · [Contributing](#-contributing) · [License](#-license)

---

## ✨ What you get

| | |
|---|---|
| 🕷️ **Polite crawler** | Same-domain BFS with depth/page caps, robots.txt + crawl-delay support, per-host rate limiting, an honest User-Agent |
| 🍜 **BeautifulSoup extraction** | Clean visible text, headings, meta tags and JSON-LD (`Person`, `Product`, `Organization`) |
| 🧑 **Names** | From JSON-LD, `author`/`by`-style context cues, and a conservative capitalised-phrase sweep |
| 📦 **Products** | From JSON-LD `Product` blocks and headings near a price/"buy now" cue |
| 📅 **Dates** | ISO, slash and written formats, plus `<meta article:published_time>` and founding years |
| 🧠 **Terminology** | Frequency-ranked unigrams/bigrams with a built-in stopword list – the jargon a site uses unusually often |
| 🔀 **Mutation engine** | Case variants, leetspeak, year/number suffixes, word joins, acronyms and nearby-word combinations |
| 📊 **HTML report** | Dark-themed summary with charts, top findings and a wordlist preview |
| 🧪 **Hardware/network-free** | A bundled fictional demo site + 27 offline tests – nothing here needs a real target to try |

---

## 🔬 How it works

### 1 · Pipeline

<p align="center"><img src="docs/img/architecture.png" alt="CrawlX pipeline: crawler, BeautifulSoup extraction, mutation engine, wordlist" width="100%"></p>

Each stage is a separate CLI command (`crawl` → `extract` → `wordlist` → `report`) so you can inspect or re-run any step, or chain them all with `crawlx run`.

### 2 · Staying polite and in scope

<p align="center"><img src="docs/img/scope.png" alt="Scope, robots.txt and rate-limit guards" width="100%"></p>

Three independent guards run before a single byte is fetched: the URL must be in the same domain (or an explicitly allowed subdomain), it must be allowed by `robots.txt` (unless you pass `--ignore-robots`), and it must respect the per-host delay. CrawlX identifies itself with a real User-Agent and never bypasses logins, paywalls or rate limits — it only requests what the site serves to any visitor.

### 3 · The mutation engine

<p align="center"><img src="docs/img/mutation.png" alt="Mutation engine: case, leetspeak, suffixes, joins" width="100%"></p>

A found word like an organisation name becomes dozens of realistic variants: joined multi-word forms, case variants, optional leetspeak, and a suffix set that includes common numbers/symbols plus **years actually found on the crawled site** (not just the current year). A small combiner also pairs nearby base words, like a founder's name with the product name.

---

## 📦 Install

```bash
git clone https://github.com/YOUR-USERNAME/crawlx.git
cd crawlx
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

Requires Python 3.10+. Dependencies: `requests`, `beautifulsoup4`, `matplotlib` (for the report charts).

---

## 🚀 Usage

```bash
# everything in one go
crawlx run https://example.com --depth 2 --max-pages 100 --mutate basic --out output/

# or step by step, inspecting each intermediate file
crawlx crawl https://example.com --depth 2 --max-pages 100 --out pages.json
crawlx extract --in pages.json --out entities.json
crawlx wordlist --in entities.json --mutate full --min-length 6 --max-length 20 --out wordlist.txt
crawlx report --entities entities.json --words wordlist.txt --crawl pages.json --url https://example.com --out report/

# try it against the bundled fictional site – no real target needed
crawlx demo --out demo-output/
```

The first run against a real target shows a responsible-use notice and asks you to type `I UNDERSTAND`; non-interactive runs (CI, cron) pass `--yes` once.

### Command reference

| Command | Purpose |
|---|---|
| `crawl` | Fetch pages within scope, save them to JSON |
| `extract` | Run BeautifulSoup extraction + keyword mining over saved pages |
| `wordlist` | Build the ranked, mutated wordlist from extracted entities |
| `report` | Render the HTML/chart summary |
| `run` | `crawl` + `extract` + `wordlist` + `report` in one command |
| `demo` | Run the full pipeline against the bundled fictional site |

### Key options

| Option | Default | Meaning |
|---|---|---|
| `--depth` | `2` | Max link-following depth from the start URL |
| `--max-pages` | `100` | Hard cap on pages fetched |
| `--delay` | `0.5` | Seconds between requests to the same host |
| `--include-subdomains` | off | Allow `*.example.com` as well as `example.com` |
| `--ignore-robots` | off | Skip robots.txt (use carefully, and only with authorisation) |
| `--include` | – | Regex: only follow URLs matching it |
| `--mutate` | `basic` | `none`, `basic`, or `full` (adds leetspeak) |
| `--min-length` / `--max-length` | `3` / `24` | Wordlist entry length bounds |
| `--max-words` | `50000` | Cap on the final wordlist size |
| `--yes` | off | Acknowledge the responsible-use notice non-interactively |

Set `CRAWLX_HOME` to relocate where the acknowledgement flag is stored.

---

## 📊 Output

All images below come from `crawlx demo` against the bundled fictional "Nimbus Forge" site — nothing here is a real company.

<p align="center"><img src="docs/img/report.png" alt="CrawlX HTML report: tiles, charts, top people/products/org names, wordlist preview" width="92%"></p>

`report/index.html` includes summary tiles, a "where base words came from" chart, a top-terminology chart, tables of the people/products/organisation names found, the dates seen, and a preview of the generated wordlist. A trimmed sample output (5,008 lines) is included at [`docs/sample_wordlist.txt`](docs/sample_wordlist.txt).

---

## 🔎 What CrawlX extracts

| Category | Sources | Notes |
|---|---|---|
| **People** | JSON-LD `Person`, `<meta name="author">`, "by/posted by/CEO/founder/director/manager Name" context cues | Capped at two capitalised words to avoid sweeping in surrounding sentence text |
| **Products** | JSON-LD `Product`, headings near a price/currency/"buy now"/"SKU" cue | Phrases matching an already-found organisation name are excluded |
| **Dates** | ISO (`2026-01-05`), slash (`03/14/2019`), written (`18 November 2025`), `<meta article:published_time>` | Years are also tallied separately and fed into the mutation suffixes |
| **Organisation name** | JSON-LD `Organization`/`WebSite`, `og:site_name`, `application-name`, `<title>` tail | |
| **Terminology** | Frequency-ranked unigrams/bigrams across all crawled pages, common English filtered out by a built-in stopword list | This is the CeWL-style half: it surfaces jargon, product codes and acronyms without classifying them |

No ML model or external NER service is used — extraction is rule-based and auditable, which keeps the tool dependency-light and makes every match traceable to a specific regex or JSON-LD field in [`crawlx/extract/`](crawlx/extract/). Rules intentionally over-generate a little; the mutation/ranking stage is what turns raw candidates into a usable list, so a stray false positive here is cheap.

---

## 🔐 Responsible use & legal

**Only crawl and test sites you own or have explicit, documented authorisation to test.** CrawlX is built to be a good citizen of the web by default:

* Identifies itself with a real, descriptive `User-Agent` — it never spoofs a browser to dodge blocks.
* Respects `robots.txt` and `Crawl-delay` unless you explicitly pass `--ignore-robots`.
* Rate-limits itself per host and enforces hard page/depth caps.
* Fetches only what a site serves to any ordinary visitor — no login bypass, no paywall bypass, no CAPTCHA solving, no rate-limit evasion.
* Shows a responsible-use notice on first run and requires acknowledgement.

**Wordlists are a tool, and so is a lock pick.** Using one against accounts, systems or people you do not own or are not authorised to test is likely illegal where you live (for example under computer-misuse or unauthorised-access laws) and may violate the target site's terms of service. CrawlX's output can contain real people's names scraped from public pages — handle, store and dispose of it the way you would any other personal data, and never publish it. This is general information, not legal advice.

---

## ⚠️ Limitations

* **Rule-based extraction is approximate.** It over-generates candidates by design (documented above); expect some noise in "products" and the generic "terminology" bucket, and expect to miss names styled in ways the regexes don't anticipate.
* **JavaScript-rendered sites** aren't executed — CrawlX reads the HTML a plain HTTP request gets back, so content injected client-side after page load won't be seen.
* **robots.txt is advisory**, not a security boundary; respecting it is about being a good citizen, not about what's technically reachable.
* **The demo site is entirely fictional** — the people, products and dates in it do not refer to any real organisation.
* Mutated wordlists can get large fast; `--max-words` and tighter length bounds keep output manageable.

---

## 🗂️ Project layout

```
crawlx-project/
├── crawlx/
│   ├── cli.py              # argparse commands: crawl/extract/wordlist/report/run/demo
│   ├── crawler.py          # BFS crawl, URL normalisation/scope, link extraction
│   ├── fetcher.py          # honest-UA HTTP session, size-capped fetch
│   ├── robots.py           # robots.txt cache + per-host rate limiter
│   ├── pipeline.py         # glues crawl → extract → wordlist, JSON (de)serialisation
│   ├── mutate.py           # case/leetspeak/suffix/join/combine rules
│   ├── wordlist.py         # base-word scoring, dedupe, length filters, export
│   ├── report.py           # dark-themed HTML + matplotlib charts
│   ├── demo.py             # serves the bundled fictional site on localhost
│   └── extract/
│       ├── __init__.py     # HTML → Document (BeautifulSoup): text, headings, meta, JSON-LD
│       ├── entities.py     # names, products, dates, org names (rules + JSON-LD)
│       └── keywords.py     # frequency-ranked terminology mining
├── tests/                  # 27 offline tests against the bundled demo site
├── docs/
│   ├── demo_site/          # fictional "Nimbus Forge" site used by `crawlx demo` and the tests
│   ├── sample_wordlist.txt # example output
│   └── img/                # diagrams + report screenshot (source .svg + rendered .png)
├── scripts/render_docs.py  # regenerates docs/img (needs playwright + chromium)
└── .github/                # CI, issue/PR templates, dependabot
```

## 🛠️ Development

```bash
pip install -e ".[dev]"
make lint test          # ruff + pytest (27 tests, all offline via the bundled demo site)
make docs-images         # regenerate docs/img (needs playwright + chromium)
```

CI runs ruff and pytest on Python 3.10 – 3.13, and a smoke test of `crawlx demo`.

## 🤝 Contributing

Issues and PRs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Changes that would make CrawlX bypass robots.txt by default, spoof its identity, evade rate limits, or target individuals will not be accepted.

## 📄 License

[MIT](LICENSE) © CrawlX contributors. The bundled demo site and all names/products in it are fictional.
