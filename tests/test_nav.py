import pytest

from pypress.index import build
from pypress.models import Page, Section, SiteIndex, page_url
from pypress.nav import (
    NavLink,
    SidebarGroup,
    find_page,
    index_payload,
    overview_markdown,
    page_layout,
    redirect_target,
    sidebar,
    top_links,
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


def test_top_links_skip_home_and_mark_active_section(index: SiteIndex) -> None:
    links = top_links(index, _page(index, "/guide/quickstart"))
    assert links == [
        NavLink("Guide", "/guide/", active=True),
        NavLink("Installation", "/installation"),
        NavLink("OGM", "/ogm/concepts"),
    ]


def test_top_links_hidden_entries_and_empty_sections() -> None:
    index = SiteIndex(
        title="t",
        nav=[
            Page(path="a.md", title="A", hidden=True),
            Section(dir="s", title="S", pages=[]),
            Section(
                dir="h", title="H", hidden=True, pages=[Page(path="h/x.md", title="X")]
            ),
        ],
    )
    assert top_links(index, None) == []


def test_sidebar_for_section_groups_subdirectories(index: SiteIndex) -> None:
    groups = sidebar(index, _page(index, "/guide/advanced/deep-dive"))
    assert groups == [
        SidebarGroup(
            None,
            (NavLink("Guide", "/guide/"), NavLink("Quickstart", "/guide/quickstart")),
        ),
        SidebarGroup(
            "Advanced",
            (NavLink("Deep", "/guide/advanced/deep-dive", active=True),),
        ),
    ]


def test_sidebar_for_root_page_lists_root_pages(index: SiteIndex) -> None:
    groups = sidebar(index, _page(index, "/installation"))
    assert [link.title for link in groups[0].links] == ["Home", "Installation"]
    assert groups[0].links[1].active


def test_sidebar_skips_hidden_pages(index: SiteIndex) -> None:
    _page(index, "/guide/quickstart").hidden = True
    groups = sidebar(index, _page(index, "/guide/"))
    assert [link.url for link in groups[0].links] == ["/guide/"]


def test_sidebar_without_pages() -> None:
    assert sidebar(SiteIndex(title="t"), None) == []


def test_section_landing_page_falls_back_to_first_visible() -> None:
    section = Section(
        dir="s",
        title="S",
        pages=[
            Page(path="s/a.md", title="A", hidden=True),
            Page(path="s/b.md", title="B"),
        ],
    )
    landing = section.landing_page()
    assert landing is not None
    assert landing.path == "s/b.md"


def test_index_payload_has_flat_visible_pages(index: SiteIndex) -> None:
    _page(index, "/ogm/concepts").hidden = True
    payload = index_payload(index)
    assert payload["title"] == "Home"
    assert payload["nav"][0]["path"] == "index.md"
    pages = {page["url"]: page for page in payload["pages"]}
    assert "/ogm/concepts" not in pages
    assert pages["/guide/quickstart"]["section"] == "Guide"
    assert pages["/installation"]["section"] is None
    assert pages["/installation"]["headings"] == [
        {"level": 2, "text": "Requirements", "id": "requirements"}
    ]


def test_overview_markdown_lists_pages(index: SiteIndex) -> None:
    text = overview_markdown(index)
    assert text.startswith("# Home\n")
    assert "- [Guide / Quickstart](/guide/quickstart)" in text
    assert "- [Installation](/installation)" in text


def test_page_layout_defaults() -> None:
    layout = page_layout({})
    assert (layout.home, layout.sidebar, layout.aside, layout.home_data) == (
        False,
        True,
        True,
        {},
    )


def test_page_layout_home_keeps_hero_and_features() -> None:
    layout = page_layout(
        {
            "layout": "home",
            "hero": {"name": "runic", "actions": [{"text": "Go", "link": "/x"}]},
            "features": [{"title": "A"}, "junk", {"title": "B"}],
            "head": [["meta", {}]],
        }
    )
    assert layout.home
    assert not layout.sidebar
    assert not layout.aside
    assert layout.home_data == {
        "hero": {"name": "runic", "actions": [{"text": "Go", "link": "/x"}]},
        "features": [{"title": "A"}, {"title": "B"}],
    }


def test_page_layout_home_tolerates_bad_types() -> None:
    layout = page_layout({"layout": "home", "hero": "x", "features": "y"})
    assert layout.home_data == {"hero": None, "features": []}


def test_page_layout_sidebar_and_aside_switches() -> None:
    layout = page_layout({"sidebar": False, "aside": False})
    assert (layout.sidebar, layout.aside) == (False, False)
    assert page_layout({"sidebar": "no"}).sidebar
