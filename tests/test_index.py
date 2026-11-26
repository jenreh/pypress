from pathlib import PurePosixPath

import pytest

from pypress.index import (
    assemble,
    build,
    cached_pages,
    default_site_name,
    nav_changed,
)
from pypress.markdown import parse_page
from pypress.models import Page, Section, SiteIndex

SOURCES = {
    "index.md": "# Home Title\n## Welcome\n",
    "installation.md": "# Installation\n## Requirements\n",
    "zeta.md": "No heading here.\n",
    "guide/index.md": "---\ntitle: Guide\n---\n# Guide overview\n",
    "guide/quickstart.md": "---\norder: 5\n---\n# Quickstart\n",
    "guide/basics.md": "# Basics\n",
    "guide/advanced/x.md": "# Advanced X\n",
    "api/reference.md": "# Reference\n",
}


def _fresh(sources: dict[str, str] | None = None) -> SiteIndex:
    return build(SOURCES if sources is None else sources, "fallback")


def _entry(index: SiteIndex, key: str) -> Page | Section:
    for entry in index.nav:
        if (isinstance(entry, Section) and entry.dir == key) or (
            isinstance(entry, Page) and entry.path == key
        ):
            return entry
    raise KeyError(key)


def _section(index: SiteIndex, name: str) -> Section:
    entry = _entry(index, name)
    assert isinstance(entry, Section)
    return entry


def _keys(entries: list[Page] | list[Page | Section]) -> list[str]:
    return [e.dir if isinstance(e, Section) else e.path for e in entries]


# --- build -----------------------------------------------------------------


def test_build_site_title_from_root_h1() -> None:
    assert _fresh().title == "Home Title"


def test_build_site_title_falls_back_without_index() -> None:
    assert build({"a.md": "# A"}, "fallback").title == "fallback"


def test_build_root_order_index_first_then_alphabetical() -> None:
    index = _fresh()
    assert _keys(index.nav) == [
        "index.md",
        "api",
        "guide",
        "installation.md",
        "zeta.md",
    ]
    assert [e.order for e in index.nav] == [10, 20, 30, 40, 50]


def test_build_section_pages_index_first_frontmatter_order_wins() -> None:
    guide = _section(_fresh(), "guide")
    assert _keys(guide.pages) == [
        "guide/quickstart.md",
        "guide/index.md",
        "guide/basics.md",
        "guide/advanced/x.md",
    ]
    assert [p.order for p in guide.pages] == [5, 10, 20, 30]


def test_build_titles_from_frontmatter_h1_or_filename() -> None:
    index = _fresh()
    assert _entry(index, "zeta.md").title == "Zeta"
    assert _section(index, "guide").pages[1].title == "Guide"
    assert _section(index, "api").title == "API"


def test_build_page_headings_and_url() -> None:
    page = _entry(_fresh(), "installation.md")
    assert isinstance(page, Page)
    assert page.url == "/installation"
    assert [h.id for h in page.headings] == ["requirements"]


def test_build_empty_sources() -> None:
    assert build({}, "x") == SiteIndex(title="x", nav=[])


# --- cache -----------------------------------------------------------------


def _stamped(sources: dict[str, str] | None = None) -> SiteIndex:
    sources = SOURCES if sources is None else sources
    parsed = {path: parse_page(text) for path, text in sources.items()}
    return assemble(parsed, "fallback", dict.fromkeys(sources, "1:1"))


def test_assemble_stores_stamps_and_explicit_order() -> None:
    guide = _section(_stamped(), "guide")
    assert guide.pages[0].stamp == "1:1"
    assert guide.pages[0].explicit_order is True
    assert guide.pages[1].explicit_order is False


def test_cached_pages_without_stored_is_empty() -> None:
    assert cached_pages(None, {"a.md": "1:1"}) == {}


def test_cached_pages_reuses_unchanged_files_only() -> None:
    stamps = dict.fromkeys(SOURCES, "1:1") | {"installation.md": "2:2"}
    cached = cached_pages(_stamped(), stamps)
    assert "installation.md" not in cached
    assert "index.md" not in cached
    assert set(cached) == set(SOURCES) - {"installation.md", "index.md"}


def test_cached_pages_rebuild_the_same_index() -> None:
    stored = _stamped()
    stamps = dict.fromkeys(SOURCES, "1:1")
    parsed = cached_pages(stored, stamps) | {
        "index.md": parse_page(SOURCES["index.md"])
    }
    assert assemble(parsed, "fallback", stamps) == stored


def test_cached_pages_skip_pages_without_stamp() -> None:
    assert cached_pages(_fresh(), dict.fromkeys(SOURCES, "")) == {}


# --- nav_changed -----------------------------------------------------------


def test_nav_changed_ignores_headings_and_stamps() -> None:
    sources = {**SOURCES, "guide/basics.md": "# Basics\n## New heading\n"}
    assert not nav_changed(_fresh(), _fresh(sources))
    assert not nav_changed(_fresh(), _stamped())


def test_nav_changed_detects_new_page() -> None:
    assert nav_changed(_fresh(), _fresh({**SOURCES, "new.md": "# N"}))


def test_nav_changed_detects_title_change() -> None:
    changed = _fresh()
    _section(changed, "guide").pages[0].title = "Other"
    assert nav_changed(_fresh(), changed)


# --- default_site_name -----------------------------------------------------


@pytest.mark.parametrize(
    ("folder", "expected"),
    [
        ("/work/runic/docs", "runic"),
        ("/work/handbook", "handbook"),
        ("/work/Docs", "work"),
        ("docs", "docs"),
        ("/", "Documentation"),
    ],
)
def test_default_site_name(folder: str, expected: str) -> None:
    assert default_site_name(PurePosixPath(folder)) == expected
