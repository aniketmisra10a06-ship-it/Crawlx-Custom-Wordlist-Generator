import json

from crawlx import pipeline
from crawlx.cli import main
from crawlx.crawler import Page


def _pages():
    return [
        Page(
            "http://x/1",
            200,
            "<html><head><title>T</title></head><body><h1>Acme Corp</h1>"
            "<p>By Jane Doe. Price: $9 USD.</p></body></html>",
        ),
    ]


def test_extract_all_and_roundtrip_serialisation(tmp_path):
    entities, term_counts = pipeline.extract_all(_pages())
    p = tmp_path / "e.json"
    pipeline.save_entities(entities, term_counts, p)
    loaded, loaded_terms = pipeline.load_entities(p)
    assert dict(loaded.people) == dict(entities.people)
    assert loaded_terms == term_counts


def test_save_load_pages_roundtrip(tmp_path):
    pages = _pages()
    p = tmp_path / "pages.json"
    pipeline.save_pages(pages, {"visited": 1}, p)
    loaded, stats = pipeline.load_pages(p)
    assert loaded[0].url == pages[0].url
    assert stats["visited"] == 1


def test_pipeline_run_end_to_end(demo_server):
    result = pipeline.run(demo_server, max_depth=2, max_pages=20, delay=0.0, mutate_level="basic")
    assert result.crawl_stats["visited"] > 0
    assert len(result.words) > 0
    assert "Priya Anand" in result.entities.people or "PriyaAnand" in result.words


def test_cli_full_pipeline(tmp_path, demo_server):
    out = tmp_path / "out"
    rc = main(["run", demo_server, "--max-pages", "20", "--delay", "0", "--yes", "--out", str(out)])
    assert rc == 0
    assert (out / "wordlist.txt").exists()
    assert (out / "index.html").exists()
    assert (out / "entities.json").exists()


def test_cli_step_by_step(tmp_path, demo_server):
    pages_json = tmp_path / "pages.json"
    entities_json = tmp_path / "entities.json"
    wordlist_txt = tmp_path / "wordlist.txt"
    assert main(["crawl", demo_server, "--max-pages", "10", "--delay", "0", "--yes", "--out", str(pages_json)]) == 0
    assert main(["extract", "--in", str(pages_json), "--out", str(entities_json)]) == 0
    assert main(["wordlist", "--in", str(entities_json), "--out", str(wordlist_txt)]) == 0
    assert json.loads(pages_json.read_text())["pages"]
    assert wordlist_txt.read_text().strip()


def test_cli_requires_acknowledgement_noninteractive(tmp_path, monkeypatch, demo_server):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    rc = main(["crawl", demo_server, "--out", str(tmp_path / "p.json")])
    assert rc == 2
