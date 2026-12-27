"""Pure: navigation view data (top bar, sidebar, lookups) from the page index."""

import re
from collections.abc import Collection, Mapping
from html import escape
from pathlib import PurePosixPath
from typing import Any

from pypress.markdown import humanize
from pypress.models import Page, Section, SiteIndex, page_url

__all__ = [
    "default_config",
    "export_href",
    "find_page",
    "index_payload",
    "overview_markdown",
    "redirect_target",
    "site_base",
    "site_config",
    "theme_styles",
]

_ROOT_INDEX = "index.md"
_PAGE_SUFFIXES = (".md", ".html")
_STYLES_KEY = "styles"
_BASE_KEY = "base"
_HTML = ".html"
_INDEX_HTML = "index.html"
_PUBLIC_PREFIX = "/public/"
_QUERY_OR_HASH = re.compile(r"[?#]")
_BAD_BASE = re.compile(r"[?#:\\]|//")


def find_page(index: SiteIndex, url: str) -> Page | None:
    return next((page for page in index.all_pages() if page.url == url), None)


def redirect_target(index: SiteIndex, url: str) -> str | None:
    """Canonical page URL for ``.md``/``.html`` links and slash variants."""
    for candidate in _url_candidates(url):
        if page := find_page(index, candidate):
            return page.url
    return None


def site_config(index: SiteIndex) -> dict[str, Any]:
    """Site config generated from the pages and sections of the index.

    Root pages and sections become ``themeConfig.nav`` links; each section gets
    its own sidebar keyed by its folder, root pages share the ``/`` sidebar.
    ``pypress.json`` overrides them key by key (``theme.merge_config``).
    """
    nav: list[dict[str, Any]] = []
    sidebar: dict[str, list[dict[str, Any]]] = {}
    root_links: list[dict[str, Any]] = []
    for entry in index.nav:
        if isinstance(entry, Section):
            if landing := entry.landing_page():
                nav.append(
                    {
                        "text": entry.title,
                        "link": landing.url,
                        "activeMatch": f"^/{re.escape(entry.dir)}/",
                    }
                )
                sidebar[f"/{entry.dir}/"] = _section_sidebar(entry)
            continue
        root_links.append(_link(entry))
        if entry.path != _ROOT_INDEX:
            nav.append(_link(entry))
    if root_links:
        sidebar["/"] = root_links
    return {
        "title": index.title,
        "markdown": {"lineNumbers": True},
        "themeConfig": {"nav": nav, "sidebar": sidebar},
    }


def default_config(index: SiteIndex, *, year: int) -> dict[str, Any]:
    """Starter ``pypress.json``: title, generated nav and sidebar, and a footer."""
    generated = site_config(index)["themeConfig"]
    return {
        "title": index.title,
        "themeConfig": {
            "nav": generated["nav"],
            "sidebar": generated["sidebar"],
            # The theme inserts footer texts as HTML.
            "footer": {
                "message": escape(index.title, quote=False),
                "copyright": f"Copyright © {year}",
            },
        },
    }


def theme_styles(config: Mapping[str, Any]) -> list[str]:
    """Extra CSS files of the site config, relative to the docs folder."""
    styles = config.get(_STYLES_KEY)
    if not isinstance(styles, list):
        return []
    found = (style.strip("/") for style in styles if isinstance(style, str))
    return [style for style in found if style]


def index_payload(index: SiteIndex) -> dict[str, Any]:
    """Index as served to the search: site title and a flat page list."""
    pages = [
        {
            "title": page.title,
            "url": page.url,
            "path": page.path,
            "section": section.title if section else None,
            "headings": [h.model_dump() for h in page.headings],
        }
        for page, section in _pages(index)
    ]
    return {"title": index.title, "pages": pages}


def site_base(config: Mapping[str, Any]) -> str | None:
    """``base`` of the site config as ``/x/``; ``/`` if unset, None if invalid."""
    value = config.get(_BASE_KEY)
    if value is None:
        return "/"
    if not isinstance(value, str) or _BAD_BASE.search(value.strip()):
        return None
    inner = value.strip().strip("/")
    return f"/{inner}/" if inner else "/"


def export_href(link: str, *, prefix: str, pages: Collection[str]) -> str:
    """A root link as written into the exported site.

    ``prefix`` leads from the page to the site root: ``../`` (relative, works
    from disk too) or the ``base`` (``/repo/``). Pages end in ``.html``, folder
    pages in ``index.html``; ``/public/x`` becomes ``x`` because the export
    copies ``public/`` to the root. External, relative and ``#`` links stay.
    """
    if not link.startswith("/") or link.startswith("//"):
        return link
    path = _QUERY_OR_HASH.split(link, maxsplit=1)[0]
    tail = link[len(path) :]
    page = next((url for url in (path, *_url_candidates(path)) if url in pages), None)
    if page is not None:
        path = page + _INDEX_HTML if page.endswith("/") else page + _HTML
    elif path.startswith(_PUBLIC_PREFIX):
        path = path.removeprefix(_PUBLIC_PREFIX[:-1])
    return prefix + path.removeprefix("/") + tail


def overview_markdown(index: SiteIndex, title: str) -> str:
    """Generated home page when the docs have no ``index.md``."""
    lines = [f"# {title}", ""]
    for page, section in _pages(index):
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


def _section_sidebar(section: Section) -> list[dict[str, Any]]:
    groups: dict[str, list[Page]] = {}
    for page in section.pages:
        groups.setdefault(_group_key(section, page), []).append(page)
    return [
        {
            "text": _group_title(key) or section.title,
            "items": [_link(page) for page in pages],
        }
        for key, pages in sorted(groups.items(), key=lambda item: item[0] != "")
    ]


def _group_key(section: Section, page: Page) -> str:
    parent = PurePosixPath(page.path).parent
    return parent.relative_to(section.dir).as_posix().removeprefix(".")


def _group_title(key: str) -> str | None:
    return " / ".join(humanize(part) for part in key.split("/")) if key else None


def _link(page: Page) -> dict[str, Any]:
    return {"text": page.title, "link": page.url}


def _pages(index: SiteIndex) -> list[tuple[Page, Section | None]]:
    found: list[tuple[Page, Section | None]] = []
    for entry in index.nav:
        if isinstance(entry, Section):
            found.extend((page, entry) for page in entry.pages)
        else:
            found.append((entry, None))
    return found
