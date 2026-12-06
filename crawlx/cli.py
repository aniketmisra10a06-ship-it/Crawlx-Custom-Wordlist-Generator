"""Command line interface: `crawlx <command>`."""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

from . import __version__, config
from .crawler import crawl as do_crawl
from .pipeline import extract_all, load_entities, load_pages, run, save_entities, save_pages
from .report import build_report
from .wordlist import build_wordlist, write_wordlist


def _need_ack(args) -> bool:
    if config.acknowledged() or getattr(args, "yes", False):
        if getattr(args, "yes", False):
            config.acknowledge()
        return True
    print(config.NOTICE)
    if not sys.stdin.isatty():
        print("Not acknowledged. Re-run with --yes after reading the notice above.", file=sys.stderr)
        return False
    if input("Type 'I UNDERSTAND' to continue: ").strip() != "I UNDERSTAND":
        return False
    config.acknowledge()
    return True


def _progress(url: str, depth: int) -> None:
    print(f"  [d{depth}] {url}", file=sys.stderr)


# ------------------------------------------------------------------ commands
def cmd_crawl(args) -> int:
    if not _need_ack(args):
        return 2
    url_filter = re.compile(args.include) if args.include else None
    cr = do_crawl(
        args.url,
        max_depth=args.depth,
        max_pages=args.max_pages,
        delay=args.delay,
        include_subdomains=args.include_subdomains,
        ignore_robots=args.ignore_robots,
        url_filter=url_filter,
        on_page=_progress if args.verbose else None,
    )
    save_pages(
        cr.pages,
        {
            "visited": cr.visited,
            "skipped_robots": cr.skipped_robots,
            "skipped_scope": cr.skipped_scope,
            "errors": cr.errors,
            "pages": len(cr.pages),
        },
        args.out,
    )
    print(
        f"crawled {cr.visited} pages ({len(cr.pages)} with content, "
        f"{cr.skipped_robots} blocked by robots.txt) → {args.out}"
    )
    if cr.errors:
        print(f"{len(cr.errors)} fetch errors (see {args.out})", file=sys.stderr)
    return 0


def cmd_extract(args) -> int:
    pages, _stats = load_pages(args.in_)
    entities, term_counts = extract_all(pages)
    save_entities(entities, term_counts, args.out)
    print(
        f"extracted: {len(entities.people)} people, {len(entities.products)} products, "
        f"{len(entities.org_names)} org names, {len(entities.dates)} dates, "
        f"{len(term_counts)} terms → {args.out}"
    )
    return 0


def cmd_wordlist(args) -> int:
    entities, term_counts = load_entities(args.in_)
    words, stats = build_wordlist(
        entities,
        term_counts,
        mutate_level=args.mutate,
        min_len=args.min_length,
        max_len=args.max_length,
        max_words=args.max_words,
    )
    write_wordlist(words, args.out)
    print(f"{stats.base_words} base words → {len(words)} wordlist entries → {args.out}")
    return 0


def cmd_report(args) -> int:
    entities, term_counts = load_entities(args.entities)
    words = Path(args.words).read_text(encoding="utf-8").splitlines() if args.words else []
    _pages, crawl_stats = load_pages(args.crawl) if args.crawl else ([], {})
    from .wordlist import BuildStats

    stats = BuildStats(base_words=len(words), mutated_words=len(words))
    path = build_report(
        start_url=args.url or "(unknown)",
        crawl_stats=crawl_stats,
        entities=entities,
        term_counts=term_counts,
        words=words,
        build_stats=stats,
        outdir=args.out,
    )
    print(f"wrote {path}")
    return 0


def cmd_run(args) -> int:
    if not _need_ack(args):
        return 2
    t0 = time.time()
    result = run(
        args.url,
        max_depth=args.depth,
        max_pages=args.max_pages,
        delay=args.delay,
        include_subdomains=args.include_subdomains,
        ignore_robots=args.ignore_robots,
        mutate_level=args.mutate,
        min_len=args.min_length,
        max_len=args.max_length,
        max_words=args.max_words,
        on_page=_progress if args.verbose else None,
    )
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    save_pages(result.pages, result.crawl_stats, out / "pages.json")
    save_entities(result.entities, result.term_counts, out / "entities.json")
    write_wordlist(result.words, out / "wordlist.txt")
    report_path = build_report(
        start_url=args.url,
        crawl_stats=result.crawl_stats,
        entities=result.entities,
        term_counts=result.term_counts,
        words=result.words,
        build_stats=result.build_stats,
        outdir=out,
    )
    print(f"crawled {result.crawl_stats['visited']} pages in {time.time() - t0:.1f}s")
    print(f"wordlist: {len(result.words)} entries → {out / 'wordlist.txt'}")
    print(f"report:   {report_path}")
    return 0


def cmd_demo(args) -> int:
    from .demo import serve_demo_site

    out = Path(args.out)
    with serve_demo_site() as base_url:
        print(f"serving bundled demo site at {base_url}")
        if args.serve_only:
            print("Ctrl-C to stop")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                return 0
        result = run(
            base_url,
            max_depth=3,
            max_pages=50,
            delay=0.0,
            mutate_level=args.mutate,
            on_page=_progress if args.verbose else None,
        )
    out.mkdir(parents=True, exist_ok=True)
    save_pages(result.pages, result.crawl_stats, out / "pages.json")
    save_entities(result.entities, result.term_counts, out / "entities.json")
    write_wordlist(result.words, out / "wordlist.txt")
    report_path = build_report(
        start_url="https://nimbusforge.example/ (bundled demo site)",
        crawl_stats=result.crawl_stats,
        entities=result.entities,
        term_counts=result.term_counts,
        words=result.words,
        build_stats=result.build_stats,
        outdir=out,
    )
    print(f"demo run: {result.crawl_stats['visited']} pages → {len(result.words)} words → {out}")
    print(f"report: {report_path}")
    return 0


# ------------------------------------------------------------------ parser
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="crawlx",
        description="CrawlX: crawls a site and generates a targeted wordlist from names, products, dates "
        "and terminology it finds. Only use it on sites you own or are authorised to test.",
    )
    p.add_argument("--version", action="version", version=f"crawlx {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def crawl_opts(sp):
        sp.add_argument("--depth", type=int, default=config.DEFAULT_DEPTH, help="max link-following depth")
        sp.add_argument("--max-pages", type=int, default=config.DEFAULT_MAX_PAGES)
        sp.add_argument("--delay", type=float, default=config.DEFAULT_DELAY, help="seconds between requests")
        sp.add_argument("--include-subdomains", action="store_true")
        sp.add_argument("--ignore-robots", action="store_true", help="do not consult robots.txt (use carefully)")
        sp.add_argument("--verbose", action="store_true", help="print each URL as it's fetched")
        sp.add_argument("--yes", action="store_true", help="acknowledge the responsible-use notice")

    def mutate_opts(sp):
        sp.add_argument("--mutate", choices=("none", "basic", "full"), default="basic")
        sp.add_argument("--min-length", type=int, default=config.DEFAULT_MIN_WORD_LEN)
        sp.add_argument("--max-length", type=int, default=config.DEFAULT_MAX_WORD_LEN)
        sp.add_argument("--max-words", type=int, default=50_000)

    c = sub.add_parser("crawl", help="crawl a site and save the raw pages")
    c.add_argument("url")
    crawl_opts(c)
    c.add_argument("--include", help="only follow URLs matching this regex")
    c.add_argument("--out", default="pages.json")
    c.set_defaults(fn=cmd_crawl)

    e = sub.add_parser("extract", help="extract entities + terminology from saved pages")
    e.add_argument("--in", dest="in_", default="pages.json")
    e.add_argument("--out", default="entities.json")
    e.set_defaults(fn=cmd_extract)

    w = sub.add_parser("wordlist", help="build a wordlist from extracted entities")
    w.add_argument("--in", dest="in_", default="entities.json")
    mutate_opts(w)
    w.add_argument("--out", default="wordlist.txt")
    w.set_defaults(fn=cmd_wordlist)

    r = sub.add_parser("report", help="build an HTML report from saved entities/wordlist")
    r.add_argument("--entities", default="entities.json")
    r.add_argument("--words", default="wordlist.txt")
    r.add_argument("--crawl", default=None, help="pages.json, for crawl stats")
    r.add_argument("--url", default=None)
    r.add_argument("--out", default="report")
    r.set_defaults(fn=cmd_report)

    run_p = sub.add_parser("run", help="crawl + extract + wordlist + report, all in one")
    run_p.add_argument("url")
    crawl_opts(run_p)
    mutate_opts(run_p)
    run_p.add_argument("--out", default="crawlx-output")
    run_p.set_defaults(fn=cmd_run)

    d = sub.add_parser("demo", help="run the full pipeline against the bundled fictional demo site")
    d.add_argument("--serve-only", action="store_true", help="just serve the demo site, don't crawl it")
    d.add_argument("--verbose", action="store_true")
    mutate_opts(d)
    d.add_argument("--out", default="crawlx-demo-output")
    d.set_defaults(fn=cmd_demo)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
