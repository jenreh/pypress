from pathlib import PurePosixPath

import pytest

from pypress.index import build, default_site_name, merge, nav_changed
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


# --- merge -----------------------------------------------------------------


def test_merge_without_stored_returns_fresh() -> None:
    fresh = _fresh()
    assert merge(fresh, None) is fresh


def test_merge_keeps_user_owned_keys() -> None:
    stored = _fresh()
    stored.title = "My Site"
    page = _entry(stored, "installation.md")
    page.title, page.order, page.hidden = "Setup", 1, True
    section = _section(stored, "guide")
    section.title, section.order = "Handbook", 99
    section.pages[2].title = "Fundamentals"

    merged = merge(_fresh(), stored)

    assert merged.title == "My Site"
    assert _keys(merged.nav)[0] == "installation.md"
    kept = _entry(merged, "installation.md")
    assert (kept.title, kept.order, kept.hidden) == ("Setup", 1, True)
    guide = _section(merged, "guide")
    assert (guide.title, guide.order) == ("Handbook", 99)
    assert _keys(merged.nav)[-1] == "guide"
    assert guide.pages[2].title == "Fundamentals"


def test_merge_refreshes_headings() -> None:
    stored = _fresh()
    sources = {**SOURCES, "installation.md": "# Installation\n## Changed\n"}
    merged = merge(_fresh(sources), stored)
    page = _entry(merged, "installation.md")
    assert isinstance(page, Page)
    assert [h.text for h in page.headings] == ["Changed"]


def test_merge_removes_deleted_files() -> None:
    stored = _fresh()
    sources = {k: v for k, v in SOURCES.items() if k != "zeta.md"}
    sources.pop("api/reference.md")
    merged = merge(_fresh(sources), stored)
    assert "zeta.md" not in _keys(merged.nav)
    assert "api" not in _keys(merged.nav)


def test_merge_appends_new_files_with_next_step() -> None:
    stored = _fresh()
    _entry(stored, "zeta.md").order = 55
    sources = {**SOURCES, "alpha.md": "# Alpha", "beta.md": "# Beta"}
    merged = merge(_fresh(sources), stored)
    assert _keys(merged.nav)[-3:] == ["zeta.md", "alpha.md", "beta.md"]
    assert [e.order for e in merged.nav[-2:]] == [60, 70]


def test_merge_new_file_frontmatter_order_wins() -> None:
    stored = _fresh()
    sources = {**SOURCES, "guide/new.md": "---\norder: 1\n---\n# New"}
    merged = merge(_fresh(sources), stored)
    guide = _section(merged, "guide")
    assert guide.pages[0].path == "guide/new.md"
    assert guide.pages[0].order == 1


def test_merge_new_section_appended() -> None:
    stored = _fresh()
    merged = merge(_fresh({**SOURCES, "ops/run.md": "# Run"}), stored)
    ops = _section(merged, "ops")
    assert _keys(merged.nav)[-1] == "ops"
    assert ops.order == 60
    assert ops.pages[0].order == 10


def test_merge_into_empty_stored_list() -> None:
    merged = merge(_fresh({"a.md": "# A"}), SiteIndex(title="t", nav=[]))
    assert [e.order for e in merged.nav] == [10]


# --- nav_changed -----------------------------------------------------------


def test_nav_changed_ignores_headings() -> None:
    sources = {**SOURCES, "guide/basics.md": "# Basics\n## New heading\n"}
    assert not nav_changed(_fresh(), _fresh(sources))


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
