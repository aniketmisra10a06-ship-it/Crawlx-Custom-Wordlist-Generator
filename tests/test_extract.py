from crawlx.extract import clean_text, parse
from crawlx.extract.entities import extract
from crawlx.extract.keywords import term_frequencies, top_terms

PAGE = """
<html><head><title>Products - Acme Robotics</title>
<meta property="og:site_name" content="Acme Robotics">
<meta property="article:published_time" content="2024-05-01T00:00:00Z">
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Product","name":"Acme Helper Bot"}
</script>
</head><body>
<h1>Acme Robotics builds helper robots</h1>
<p>Posted by Jane Doe on May 1, 2024. Price: $499 USD. Buy now.</p>
<p>The Acme Helper Bot ships with firmware tuned by our robotics team since 2021.</p>
</body></html>
"""


def test_clean_text_strips_control_and_bidi_chars():
    assert clean_text("a\x00b‮c   d") == "a b c d"


def test_parse_extracts_title_headings_meta_jsonld():
    doc = parse("http://x/", PAGE)
    assert doc.title == "Products - Acme Robotics"
    assert "Acme Robotics builds helper robots" in doc.headings
    assert doc.meta["og:site_name"] == "Acme Robotics"
    assert doc.jsonld[0]["name"] == "Acme Helper Bot"


def test_parse_strips_script_and_style():
    html = "<html><body><script>evil()</script><style>.a{}</style><p>hi</p></body></html>"
    doc = parse("http://x/", html)
    assert "evil" not in doc.full_text
    assert doc.paragraphs == ["hi"]


def test_entity_extraction_people_products_dates_org():
    doc = parse("http://x/", PAGE)
    ent = extract(doc)
    assert "Jane Doe" in ent.people
    assert "Acme Helper Bot" in ent.products
    assert "Acme Robotics" in ent.org_names
    assert "2024-05-01" in ent.dates or any(d.startswith("2024-05-01") for d in ent.dates)
    assert ent.years["2021"] >= 1


def test_context_regex_does_not_swallow_trailing_lowercase_word():
    doc = parse("http://x/", "<html><body><p>Founded by Jane Doe and John Smith in 2020.</p></body></html>")
    ent = extract(doc)
    assert "Jane Doe" in ent.people
    assert "Jane Doe and" not in ent.people
    assert not any(name.endswith(" and") for name in ent.people)


def test_term_frequencies_filters_stopwords_and_ranks():
    counts = term_frequencies(["The quick brown fox jumps over the lazy dog. Fox fox fox."])
    top = top_terms(counts, min_count=1)
    words = [w for w, _ in top]
    assert "fox" in words
    assert "the" not in words and "over" not in words
