#!/usr/bin/env python3
"""Regenerate every image in docs/img: SVG diagrams + a live report screenshot from the bundled demo site.

python scripts/render_docs.py        # needs: playwright (+ chromium), matplotlib, bs4, requests
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
IMG = ROOT / "docs" / "img"


def render_svgs(page) -> None:
    for svg in sorted(IMG.glob("*.svg")):
        txt = svg.read_text()
        w, h = map(float, re.search(r'viewBox="0 0 (\d+) (\d+)"', txt).groups())
        page.set_viewport_size({"width": int(w), "height": int(h)})
        page.set_content(f"<body style='margin:0;background:#0b1220'>{txt}</body>")
        page.screenshot(path=str(IMG / f"{svg.stem}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})
        print("svg ->", svg.stem + ".png")


def demo_report(page) -> None:
    from crawlx.demo import serve_demo_site
    from crawlx.pipeline import run as run_pipeline
    from crawlx.report import build_report
    from crawlx.wordlist import write_wordlist

    tmp = Path(tempfile.mkdtemp())
    with serve_demo_site() as base_url:
        result = run_pipeline(base_url, max_depth=3, max_pages=50, delay=0.0, mutate_level="basic")
        write_wordlist(result.words, tmp / "wordlist.txt")
        build_report(
            start_url="https://nimbusforge.example/",
            crawl_stats=result.crawl_stats,
            entities=result.entities,
            term_counts=result.term_counts,
            words=result.words,
            build_stats=result.build_stats,
            outdir=tmp,
        )
    import shutil

    shutil.copy(tmp / "sources.png", IMG / "report_sources.png")
    shutil.copy(tmp / "terms.png", IMG / "report_terms.png")
    (tmp / "wordlist.txt").rename(IMG.parent / "sample_wordlist.txt")

    page.set_viewport_size({"width": 1200, "height": 900})
    page.goto((tmp / "index.html").as_uri())
    page.wait_for_timeout(300)
    page.screenshot(path=str(IMG / "report.png"), full_page=True)
    print("report -> report.png, report_sources.png, report_terms.png")
    print("sample wordlist ->", IMG.parent / "sample_wordlist.txt", f"({len(result.words)} entries)")


def main() -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(device_scale_factor=2).new_page()
        render_svgs(page)
        demo_report(page)
        browser.close()


if __name__ == "__main__":
    main()
