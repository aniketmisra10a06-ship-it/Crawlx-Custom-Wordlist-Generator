from crawlx.crawler import crawl, extract_links, normalize_url


def test_normalize_url_strips_fragment_trailing_slash_and_tracking_params():
    a = normalize_url("HTTP://Example.com/Products/?utm_source=x&id=1#section")
    assert a == "http://example.com/Products?id=1"
    assert normalize_url("http://example.com/") == "http://example.com/"


def test_extract_links_resolves_and_filters(tmp_path):
    html = """
    <a href="/a">a</a> <a href="https://other.com/b">b</a> <a href="#frag">frag</a>
    <a href="mailto:x@y.com">mail</a> <a href="/img.png">img</a> <a href="c/">c</a>
    """
    links = extract_links("http://example.com/dir/", html)
    assert "http://example.com/a" in links
    assert "http://example.com/dir/c" in links
    assert "https://other.com/b" in links  # scope is enforced by crawl(), not extract_links()
    assert not any(link.endswith(".png") for link in links)
    assert not any("mailto" in link for link in links)
    assert not any("frag" in link and "#" in link for link in links)


def test_crawl_respects_robots_scope_and_depth(demo_server):
    result = crawl(demo_server, max_depth=3, max_pages=50, delay=0.0)
    urls = {p.url for p in result.pages}
    assert any("team.html" in u for u in urls)
    assert any("products" in u for u in urls)
    assert not any("private" in u for u in urls)
    assert result.skipped_robots >= 1


def test_crawl_ignore_robots_reaches_private(demo_server):
    result = crawl(demo_server, max_depth=3, max_pages=50, delay=0.0, ignore_robots=True)
    assert any("private" in p.url for p in result.pages)


def test_crawl_max_pages_is_a_hard_cap(demo_server):
    result = crawl(demo_server, max_depth=5, max_pages=2, delay=0.0)
    assert result.visited <= 2
