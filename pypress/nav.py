"""Pure: navigation view data (top bar, sidebar, lookups) from the site index."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from pypress.markdown import humanize
from pypress.models import Page, Section, SiteIndex, page_url

__all__ = [
    "NavLink",
    "PageLayout",
    "SidebarGroup",
    "find_page",
    "index_payload",
    "overview_markdown",
    "page_layout",
    "redirect_target",
    "section_of",
    "sidebar",
    "top_links",
]

_ROOT_INDEX = "index.md"
_PAGE_SUFFIXES = (".md", ".html")


@dataclass(frozen=True)
class NavLink:
    title: str
    url: str
    active: bool = False


@dataclass(frozen=True)
class SidebarGroup:
    title: str | None
    links: tuple[NavLink, ...]


@dataclass(frozen=True)
class PageLayout:
    """VitePress layout switches from a page's frontmatter."""

    home: bool = False
    sidebar: bool = True
    aside: bool = True
    home_data: dict[str, Any] = field(default_factory=dict)


def page_layout(meta: Mapping[str, Any]) -> PageLayout:
    """``layout: home`` (hero, features), ``sidebar: false``, ``aside: false``."""
    home = meta.get("layout") == "home"
    hero = meta.get("hero")
    features = meta.get("features")
    return PageLayout(
        home=home,
        sidebar=not home and meta.get("sidebar") is not False,
        aside=not home and meta.get("aside") is not False,
        home_data={
            "hero": hero if isinstance(hero, dict) else None,
            "features": [f for f in features if isinstance(f, dict)]
            if isinstance(features, list)
            else [],
        }
        if home
        else {},
    )


def find_page(index: SiteIndex, url: str) -> Page | None:
    return next((page for page in index.all_pages() if page.url == url), None)


def section_of(index: SiteIndex, page: Page) -> Section | None:
    return next(
        (
            entry
            for entry in index.nav
            if isinstance(entry, Section) and page in entry.pages
        ),
        None,
    )


def redirect_target(index: SiteIndex, url: str) -> str | None:
    """Canonical page URL for ``.md``/``.html`` links and slash variants."""
    for candidate in _url_candidates(url):
        if page := find_page(index, candidate):
            return page.url
    return None


def top_links(index: SiteIndex, current: Page | None) -> list[NavLink]:
    """Visible root pages (except home) and sections, in nav order."""
    active_section = section_of(index, current) if current else None
    links: list[NavLink] = []
    for entry in index.nav:
        if entry.hidden:
            continue
        if isinstance(entry, Section):
            if landing := entry.landing_page():
                links.append(NavLink(entry.title, landing.url, entry is active_section))
        elif entry.path != _ROOT_INDEX:
            links.append(NavLink(entry.title, entry.url, entry is current))
    return links


def sidebar(index: SiteIndex, current: Page | None) -> list[SidebarGroup]:
    """Pages of the current page's section, grouped by subdirectory."""
    section = section_of(index, current) if current else None
    if section is None:
        root_pages = [e for e in index.nav if isinstance(e, Page) and not e.hidden]
        return [SidebarGroup(None, _links(root_pages, current))] if root_pages else []
    return _grouped(section, current)


def index_payload(index: SiteIndex) -> dict[str, Any]:
    """Index as served to the client: stored data plus a flat page list."""
    payload = index.model_dump(mode="json")
    payload["pages"] = [
        {
            "title": page.title,
            "url": page.url,
            "path": page.path,
            "section": section.title if section else None,
            "headings": [h.model_dump() for h in page.headings],
        }
        for page, section in _visible_pages(index)
    ]
    return payload


def overview_markdown(index: SiteIndex) -> str:
    """Generated home page when the docs have no ``index.md``."""
    lines = [f"# {index.title}", ""]
    for page, section in _visible_pages(index):
        prefix = f"{section.title} / " if section else ""
        lines.append(f"- [{prefix}{page.title}]({page.url})")
    return "\n".join(lines) + "\n"


def _url_candidates(url: str) -> list[str]:
    candidates = [
        page_url(url.removesuffix(suffix).lstrip("/") + ".md")
        for suffix in _PAGE_SUFFIXES
        if url.endswith(suffix)
    ]
    if url.endswith("/") and url != "/":
        candidates.append(url.rstrip("/"))
    else:
        candidates.append(url + "/")
    return candidates


def _grouped(section: Section, current: Page | None) -> list[SidebarGroup]:
    groups: dict[str, list[Page]] = {}
    for page in section.pages:
        if not page.hidden:
            groups.setdefault(_group_key(section, page), []).append(page)
    return [
        SidebarGroup(_group_title(key), _links(pages, current))
        for key, pages in sorted(groups.items(), key=lambda item: item[0] != "")
    ]


def _group_key(section: Section, page: Page) -> str:
    parent = PurePosixPath(page.path).parent
    return parent.relative_to(section.dir).as_posix().removeprefix(".")


def _group_title(key: str) -> str | None:
    return " / ".join(humanize(part) for part in key.split("/")) if key else None


def _links(pages: list[Page], current: Page | None) -> tuple[NavLink, ...]:
    return tuple(NavLink(page.title, page.url, page is current) for page in pages)


def _visible_pages(index: SiteIndex) -> list[tuple[Page, Section | None]]:
    visible: list[tuple[Page, Section | None]] = []
    for entry in index.nav:
        if entry.hidden:
            continue
        if isinstance(entry, Section):
            visible.extend((page, entry) for page in entry.pages if not page.hidden)
        else:
            visible.append((entry, None))
    return visible
