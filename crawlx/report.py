"""Dark-themed HTML summary of a run: what was crawled, what was found, a peek at the wordlist."""

from __future__ import annotations

import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .extract.entities import Entities  # noqa: E402

BG, PANEL, GRID, TEXT, MUTED = "#0b1220", "#111a2c", "#22304a", "#dbe7ff", "#8aa0c4"
TEAL, AMBER, CORAL, VIOLET = "#2dd4bf", "#fbbf24", "#fb7185", "#a78bfa"

_CSS = """body{margin:0;background:#0b1220;color:#dbe7ff;font:15px/1.55 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:32px 20px}h1{margin:0 0 4px}p.sub{color:#8aa0c4;margin:0 0 24px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:24px}
.tile{background:#111a2c;border:1px solid #22304a;border-radius:10px;padding:14px}
.tile b{display:block;font-size:26px;color:#2dd4bf}.tile span{color:#8aa0c4;font-size:12px}
img{width:100%;border-radius:10px;border:1px solid #22304a;margin:8px 0 20px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:20px}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:4px 8px;border-bottom:1px solid #22304a;text-align:left}
code{background:#111a2c;padding:2px 6px;border-radius:4px;color:#2dd4bf}
.note{background:#111a2c;border-left:3px solid #fbbf24;padding:10px 14px;border-radius:6px;color:#c9d6ee}
.sample{columns:3;column-gap:16px;font-size:13px;color:#c9d6ee}"""


def _style():
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "axes.facecolor": PANEL,
            "savefig.facecolor": BG,
            "axes.edgecolor": GRID,
            "axes.labelcolor": MUTED,
            "text.color": TEXT,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "grid.color": GRID,
            "grid.alpha": 0.6,
            "axes.grid": True,
            "axes.axisbelow": True,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlecolor": TEXT,
            "legend.frameon": False,
        }
    )


def _sources_chart(build_stats, path: Path) -> None:
    _style()
    fig, ax = plt.subplots(figsize=(6, 3.6))
    items = sorted(build_stats.by_source.items(), key=lambda kv: -kv[1])
    colors = {"person": TEAL, "product": VIOLET, "org": AMBER, "term": "#60a5fa", "year": CORAL}
    ax.barh([k for k, _ in items], [v for _, v in items], color=[colors.get(k, "#60a5fa") for k, _ in items])
    ax.invert_yaxis()
    ax.set_xlabel("base words")
    ax.set_title("Where base words came from", loc="left")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _terms_chart(term_counts, path: Path, n: int = 12) -> None:
    _style()
    top = term_counts[:n]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    if not top:
        ax.text(0.5, 0.5, "no terms", ha="center", va="center", color=MUTED, transform=ax.transAxes)
    else:
        names, counts = zip(*top, strict=False)
        ax.barh(range(len(names)), counts, color="#60a5fa")
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels(names, fontsize=9)
        ax.invert_yaxis()
        ax.set_xlabel("occurrences across crawled pages")
    ax.set_title("Most distinctive terminology", loc="left")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def build_report(
    *,
    start_url: str,
    crawl_stats: dict,
    entities: Entities,
    term_counts: list,
    words: list[str],
    build_stats,
    outdir: str | Path,
) -> Path:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    _sources_chart(build_stats, out / "sources.png")
    _terms_chart(term_counts, out / "terms.png")

    def esc(x) -> str:
        return html.escape(str(x))

    tiles = "".join(
        f'<div class="tile"><b>{esc(v)}</b><span>{esc(k)}</span></div>'
        for k, v in [
            ("pages crawled", crawl_stats.get("pages", 0)),
            ("blocked by robots.txt", crawl_stats.get("skipped_robots", 0)),
            ("people found", len(entities.people)),
            ("products found", len(entities.products)),
            ("dates found", len(entities.dates)),
            ("wordlist size", len(words)),
        ]
    )

    def top_table(counter, n=10) -> str:
        rows = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in counter.most_common(n))
        if not rows:
            return "<p class='sub'>none found</p>"
        return f"<table><tr><th>value</th><th>count</th></tr>{rows}</table>"

    sample = "".join(f"<div>{esc(w)}</div>" for w in words[:90])

    body = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CrawlX report</title><style>{_CSS}</style><main>
<h1>CrawlX report</h1><p class="sub">target: <code>{esc(start_url)}</code></p>
<div class="tiles">{tiles}</div>
<div class="cols"><img src="sources.png" alt="base word sources"><img src="terms.png" alt="top terminology"></div>
<div class="cols">
<div><h3>Top people</h3>{top_table(entities.people)}</div>
<div><h3>Top products</h3>{top_table(entities.products)}</div>
</div>
<div class="cols">
<div><h3>Organisation names</h3>{top_table(entities.org_names)}</div>
<div><h3>Dates found</h3><p class="sub">{", ".join(sorted(entities.dates)[:20]) or "none"}</p></div>
</div>
<h3>Wordlist preview (first 90 of {len(words)})</h3>
<div class="sample">{sample}</div>
<p class="note">Only crawl sites you own or are authorised to test. This report and its wordlist may contain
personal names scraped from public pages – handle and store it accordingly.</p>
</main></html>"""
    path = out / "index.html"
    path.write_text(body, encoding="utf-8")
    return path
