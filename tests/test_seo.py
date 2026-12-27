import pytest

from pypress import seo

ROOT = "https://docs.example.com/en/latest/"


def _tags(config: dict, meta: dict | None = None, **keys: object) -> str:
    options: dict = {"title": "Page | Site", "url": "/guide/x", "html": True}
    options.update(keys)
    return "\n".join(seo.head_tags(config, meta or {}, **options))


def _config(**keys: object) -> dict:
    return {"title": "Site", "sitemap": {"hostname": ROOT}, **keys}


@pytest.mark.parametrize(
    ("hostname", "expected"),
    [
        ("https://example.com", "https://example.com/"),
        (" http://example.com/docs/ ", "http://example.com/docs/"),
        ("example.com", None),
        ("ftp://example.com", None),
        ("https://", None),
        ("https://example.com/?a=1", None),
        ("https://example.com/#x", None),
        ("https://[broken", None),
        (7, None),
    ],
)
def test_site_url(hostname: object, expected: str | None) -> None:
    assert seo.site_url({"sitemap": {"hostname": hostname}}) == expected


def test_site_url_without_sitemap_block() -> None:
    assert seo.site_url({}) is None
    assert seo.site_url({"sitemap": True}) is None


@pytest.mark.parametrize(
    ("url", "html", "expected"),
    [
        ("/", True, ROOT),
        ("/guide/", True, ROOT + "guide/"),
        ("/guide/x", True, ROOT + "guide/x.html"),
        ("/guide/x", False, ROOT + "guide/x"),
        ("/ein weg", True, ROOT + "ein%20weg.html"),
    ],
)
def test_canonical_url(url: str, html: bool, expected: str) -> None:
    assert seo.canonical_url(ROOT, url, html=html) == expected


def test_tags_with_hostname() -> None:
    tags = _tags(_config(description="All about it"))
    assert f'<link rel="canonical" href="{ROOT}guide/x.html">' in tags
    assert f'<meta property="og:url" content="{ROOT}guide/x.html">' in tags
    assert '<meta property="og:title" content="Page | Site">' in tags
    assert '<meta property="og:site_name" content="Site">' in tags
    assert '<meta property="og:type" content="website">' in tags
    assert '<meta name="description" content="All about it">' in tags
    assert '<meta property="og:description" content="All about it">' in tags
    assert '<meta name="twitter:card" content="summary">' in tags
    assert '<meta name="twitter:title" content="Page | Site">' in tags
    assert '<meta name="twitter:description" content="All about it">' in tags


def test_tags_without_hostname_have_no_urls() -> None:
    tags = _tags({"title": "Site"})
    assert "canonical" not in tags
    assert "og:url" not in tags
    assert "description" not in tags
    assert 'property="og:title"' in tags


def test_frontmatter_description_wins() -> None:
    tags = _tags(_config(description="site"), {"description": "page"})
    assert '<meta name="description" content="page">' in tags
    assert 'content="site"' not in tags


def test_values_are_escaped() -> None:
    tags = _tags({"title": "Site"}, {"description": '"><script>'}, title="a<b")
    assert "<script>" not in tags
    assert 'content="a&lt;b"' in tags


def test_head_entries_from_config_and_frontmatter() -> None:
    config = _config(head=[["meta", {"name": "theme-color", "content": "#000"}]])
    meta = {"head": [["script", {"type": "application/ld+json"}, '{"a": "</b>"}']]}
    tags = _tags(config, meta)
    assert '<meta name="theme-color" content="#000">' in tags
    assert '<script type="application/ld+json">{"a": "<\\/b>"}</script>' in tags


def test_head_replaces_generated_tags() -> None:
    head = [
        ["meta", {"property": "og:title", "content": "Mine"}],
        ["link", {"rel": "canonical", "href": "https://other.example/"}],
    ]
    tags = _tags(_config(head=head))
    assert tags.count("og:title") == 1
    assert 'content="Mine"' in tags
    assert tags.count('rel="canonical"') == 1
    assert "https://other.example/" in tags


def test_page_head_replaces_config_head() -> None:
    config = _config(head=[["meta", {"name": "robots", "content": "all"}]])
    meta = {"head": [["meta", {"name": "robots", "content": "noindex"}]]}
    tags = _tags(config, meta)
    assert tags.count('name="robots"') == 1
    assert "noindex" in tags


def test_social_image_is_made_absolute() -> None:
    head = [["meta", {"property": "og:image", "content": "/public/og.png"}]]
    tags = _tags(_config(head=head))
    assert f'content="{ROOT}og.png"' in tags
    assert '<meta name="twitter:card" content="summary_large_image">' in tags


def test_head_links_are_rewritten() -> None:
    head = [["link", {"rel": "icon", "href": "/favicon.ico"}]]
    tags = _tags({"head": head}, href=lambda link: "../" + link.lstrip("/"))
    assert 'href="../favicon.ico"' in tags


def test_invalid_head_entries_are_skipped() -> None:
    head = [
        "meta",
        ["div", {"id": "x"}],
        ["meta"],
        ["meta", "name"],
        ["meta", {'a"><b': "1", "name": "ok", "content": "2"}],
        ["script", {"async": True, "defer": False, "src": "/a.js"}],
    ]
    tags = _tags({"head": head})
    assert "<div" not in tags
    assert "<b" not in tags
    assert '<meta name="ok" content="2">' in tags
    assert '<script async src="/a.js"></script>' in tags


def test_not_found_page_has_only_head_entries() -> None:
    head = [["meta", {"name": "theme-color", "content": "#000"}]]
    tags = _tags(_config(head=head, description="d"), url=None)
    assert tags == '<meta name="theme-color" content="#000">'


def test_sitemap_xml() -> None:
    xml = seo.sitemap_xml([ROOT, ROOT + "a&b.html"])
    assert xml.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert f"<url><loc>{ROOT}</loc></url>" in xml
    assert "a&amp;b.html" in xml


def test_robots_txt() -> None:
    assert seo.robots_txt(None) == "User-agent: *\nAllow: /\n"
    assert seo.robots_txt(ROOT).endswith(f"\n\nSitemap: {ROOT}sitemap.xml\n")


def test_llms_txt_lists_links_per_section() -> None:
    sections = [
        ("Pages", [seo.LlmsLink("Home", "index.md")]),
        ("Guide", [seo.LlmsLink("A [b]", "guide/a.md", "What it\n  does")]),
        ("Empty", []),
    ]
    assert seo.llms_txt("Site", "About\nit", sections) == (
        "# Site\n\n> About it\n\n"
        "## Pages\n\n- [Home](index.md)\n\n"
        "## Guide\n\n- [A \\[b\\]](guide/a.md): What it does\n"
    )


def test_llms_txt_without_summary() -> None:
    assert seo.llms_txt("Site", None, []) == "# Site\n"
