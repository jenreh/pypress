import pytest

from pypress.index import build
from pypress.models import Page, Section, SiteIndex, page_url
from pypress.nav import (
    default_config,
    export_href,
    find_page,
    index_payload,
    overview_markdown,
    redirect_target,
    site_base,
    site_config,
    theme_styles,
)

SOURCES = {
    "index.md": "# Home\n",
    "installation.md": "# Installation\n## Requirements\n",
    "guide/index.md": "# Guide\n",
    "guide/quickstart.md": "# Quickstart\n## First steps\n",
    "guide/advanced/deep-dive.md": "# Deep\n",
    "ogm/concepts.md": "# Concepts\n",
}


@pytest.fixture
def index() -> SiteIndex:
    return build(SOURCES, "site")


def _page(index: SiteIndex, url: str) -> Page:
    page = find_page(index, url)
    assert page is not None
    return page


@pytest.mark.parametrize(
    ("path", "url"),
    [
        ("index.md", "/"),
        ("installation.md", "/installation"),
        ("ogm/concepts.md", "/ogm/concepts"),
        ("x/index.md", "/x/"),
        ("a/b/index.md", "/a/b/"),
        ("reindex.md", "/reindex"),
    ],
)
def test_page_url(path: str, url: str) -> None:
    assert page_url(path) == url


def test_find_page(index: SiteIndex) -> None:
    assert _page(index, "/guide/").path == "guide/index.md"
    assert find_page(index, "/missing") is None


@pytest.mark.parametrize(
    ("url", "target"),
    [
        ("/installation.md", "/installation"),
        ("/installation.html", "/installation"),
        ("/guide/index.md", "/guide/"),
        ("/guide", "/guide/"),
        ("/installation/", "/installation"),
        ("/index.md", "/"),
        ("/missing.md", None),
        ("/ogm", None),
    ],
)
def test_redirect_target(index: SiteIndex, url: str, target: str | None) -> None:
    assert redirect_target(index, url) == target


def test_site_config_nav_links_root_pages_and_sections(index: SiteIndex) -> None:
    config = site_config(index)
    assert config["title"] == "Home"
    assert config["markdown"] == {"lineNumbers": True}
    assert config["themeConfig"]["nav"] == [
        {"text": "Guide", "link": "/guide/", "activeMatch": "^/guide/"},
        {"text": "Installation", "link": "/installation"},
        {"text": "OGM", "link": "/ogm/concepts", "activeMatch": "^/ogm/"},
    ]


def test_site_config_sidebar_per_section_and_root(index: SiteIndex) -> None:
    sidebar = site_config(index)["themeConfig"]["sidebar"]
    assert sidebar["/guide/"] == [
        {
            "text": "Guide",
            "items": [
                {"text": "Guide", "link": "/guide/"},
                {"text": "Quickstart", "link": "/guide/quickstart"},
            ],
        },
        {
            "text": "Advanced",
            "items": [{"text": "Deep", "link": "/guide/advanced/deep-dive"}],
        },
    ]
    assert sidebar["/"] == [
        {"text": "Home", "link": "/"},
        {"text": "Installation", "link": "/installation"},
    ]


@pytest.mark.parametrize(
    ("styles", "expected"),
    [
        (["custom.css", "/theme/extra.css", "", 3], ["custom.css", "theme/extra.css"]),
        ("custom.css", []),
        (None, []),
    ],
)
def test_theme_styles(styles: object, expected: list[str]) -> None:
    assert theme_styles({"styles": styles}) == expected


def test_site_config_skips_empty_sections() -> None:
    index = SiteIndex(
        title="t",
        nav=[
            Section(dir="s", title="S", pages=[]),
            Section(dir="v", title="V", pages=[Page(path="v/b.md", title="B")]),
        ],
    )
    theme = site_config(index)["themeConfig"]
    assert theme["nav"] == [{"text": "V", "link": "/v/b", "activeMatch": "^/v/"}]
    assert theme["sidebar"] == {
        "/v/": [{"text": "V", "items": [{"text": "B", "link": "/v/b"}]}]
    }


def test_section_landing_page_falls_back_to_first_page() -> None:
    section = Section(
        dir="s",
        title="S",
        pages=[Page(path="s/b.md", title="B"), Page(path="s/c.md", title="C")],
    )
    landing = section.landing_page()
    assert landing is not None
    assert landing.path == "s/b.md"
    assert Section(dir="e", title="E").landing_page() is None


def test_index_payload_has_title_and_flat_pages(index: SiteIndex) -> None:
    payload = index_payload(index)
    assert set(payload) == {"title", "pages"}
    assert payload["title"] == "Home"
    pages = {page["url"]: page for page in payload["pages"]}
    assert pages["/ogm/concepts"]["section"] == "OGM"
    assert pages["/guide/quickstart"]["section"] == "Guide"
    assert pages["/installation"]["section"] is None
    assert pages["/installation"]["headings"] == [
        {"level": 2, "text": "Requirements", "id": "requirements"}
    ]


def test_overview_markdown_lists_pages(index: SiteIndex) -> None:
    text = overview_markdown(index, "Configured")
    assert text.startswith("# Configured\n")
    assert "- [Guide / Quickstart](/guide/quickstart)" in text
    assert "- [Installation](/installation)" in text


def test_default_config_has_title_and_generated_navigation(index: SiteIndex) -> None:
    generated = site_config(index)["themeConfig"]
    assert default_config(index, year=2031) == {
        "title": "Home",
        "themeConfig": {
            "nav": generated["nav"],
            "sidebar": generated["sidebar"],
            "footer": {"message": "Home", "copyright": "Copyright © 2031"},
        },
    }


PAGE_URLS = frozenset({"/", "/installation", "/guide/", "/guide/quickstart"})


@pytest.mark.parametrize(
    ("link", "prefix", "expected"),
    [
        ("/installation", "", "installation.html"),
        ("/guide/quickstart#first-steps", "", "guide/quickstart.html#first-steps"),
        ("/guide/quickstart?x=1#a", "../", "../guide/quickstart.html?x=1#a"),
        ("/guide/", "", "guide/index.html"),
        ("/guide", "../", "../guide/index.html"),
        ("/guide/quickstart.md", "", "guide/quickstart.html"),
        ("/installation.html", "", "installation.html"),
        ("/", "", "index.html"),
        ("/", "../../", "../../index.html"),
        ("/logo.svg", "../", "../logo.svg"),
        ("/unknown", "", "unknown"),
        ("/installation", "/repo/", "/repo/installation.html"),
        ("/", "/repo/", "/repo/index.html"),
        ("/logo.svg", "/", "/logo.svg"),
        ("/public/favicon.svg", "/repo/", "/repo/favicon.svg"),
        ("https://example.com/x", "../", "https://example.com/x"),
        ("//cdn.example.com/x", "../", "//cdn.example.com/x"),
        ("mailto:a@example.com", "../", "mailto:a@example.com"),
        ("#top", "../", "#top"),
        ("guide/quickstart", "../", "guide/quickstart"),
    ],
)
def test_export_href(link: str, prefix: str, expected: str) -> None:
    assert export_href(link, prefix=prefix, pages=PAGE_URLS) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "/"),
        ("/", "/"),
        ("/repo/", "/repo/"),
        ("repo", "/repo/"),
        ("/a/b", "/a/b/"),
        ("  /repo/  ", "/repo/"),
        (42, None),
        ("https://example.com/", None),
        ("/repo?x", None),
    ],
)
def test_site_base(value: object, expected: str | None) -> None:
    assert site_base({} if value is None else {"base": value}) == expected


def test_default_config_footer_names_the_site_and_the_year() -> None:
    index = SiteIndex(title="Tips & <Tricks>")

    footer = default_config(index, year=2031)["themeConfig"]["footer"]

    assert footer == {
        "message": "Tips &amp; &lt;Tricks&gt;",
        "copyright": "Copyright © 2031",
    }
