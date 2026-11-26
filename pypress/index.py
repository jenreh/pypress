"""Pure: build the page index from parsed pages and reuse unchanged cache entries."""

from collections.abc import Mapping, Sequence
from pathlib import PurePath
from typing import Any

from pypress.markdown import ParsedPage, humanize, parse_page
from pypress.models import Page, Section, SiteIndex

__all__ = [
    "ORDER_STEP",
    "assemble",
    "build",
    "cached_pages",
    "default_site_name",
    "nav_changed",
]

ORDER_STEP = 10
_GENERIC_DOC_DIRS = {"doc", "docs", "documentation"}
_ROOT_INDEX = "index.md"


def build(sources: Mapping[str, str], fallback_title: str) -> SiteIndex:
    """Fresh index from ``{relative posix path: markdown text}``."""
    parsed = {path: parse_page(text) for path, text in sources.items()}
    return assemble(parsed, fallback_title)


def assemble(
    parsed: Mapping[str, ParsedPage],
    fallback_title: str,
    stamps: Mapping[str, str] | None = None,
) -> SiteIndex:
    """Index from ``{relative posix path: parsed page}``; stamps go to the pages."""
    stamps = stamps or {}
    pages = [_page(path, page, stamps.get(path, "")) for path, page in parsed.items()]
    root_pages: list[Page | Section] = [p for p in pages if "/" not in p.path]
    sections = _sections([p for p in pages if "/" in p.path])
    return SiteIndex(
        title=_site_title(parsed, fallback_title),
        nav=_numbered([*root_pages, *sections]),
    )


def cached_pages(
    stored: SiteIndex | None, stamps: Mapping[str, str]
) -> dict[str, ParsedPage]:
    """Parsed pages of ``stored`` whose file stamp is unchanged.

    The root ``index.md`` is never reused: its ``# Heading`` is the site title.
    """
    if stored is None:
        return {}
    return {
        page.path: ParsedPage(
            title=page.title,
            h1=None,
            order=page.order if page.explicit_order else None,
            headings=tuple(page.headings),
        )
        for page in stored.all_pages()
        if page.path != _ROOT_INDEX
        and page.stamp
        and stamps.get(page.path) == page.stamp
    }


def nav_changed(old: SiteIndex, new: SiteIndex) -> bool:
    """True when anything but headings and file stamps differs."""
    return _nav_shape(old) != _nav_shape(new)


def default_site_name(folder: PurePath) -> str:
    """Folder name; for generic names like ``docs`` the parent's name."""
    if folder.name.lower() in _GENERIC_DOC_DIRS and folder.parent.name:
        return folder.parent.name
    return folder.name or "Documentation"


def _page(path: str, parsed: ParsedPage, stamp: str) -> Page:
    stem = PurePath(path).stem
    return Page(
        path=path,
        title=parsed.title or humanize(stem),
        order=parsed.order or 0,
        explicit_order=parsed.order is not None,
        stamp=stamp,
        headings=list(parsed.headings),
    )


def _sections(pages: list[Page]) -> list[Section]:
    grouped: dict[str, list[Page]] = {}
    for page in pages:
        grouped.setdefault(page.path.split("/", 1)[0], []).append(page)
    return [
        Section(dir=name, title=humanize(name), pages=_numbered(members))
        for name, members in sorted(grouped.items())
    ]


def _site_title(parsed: Mapping[str, ParsedPage], fallback: str) -> str:
    home = parsed.get(_ROOT_INDEX)
    return (home.h1 if home else None) or fallback


def _numbered[E: Page | Section](entries: Sequence[E]) -> list[E]:
    numbered: list[E] = []
    next_order = ORDER_STEP
    for entry in sorted(entries, key=_default_key):
        if _has_explicit_order(entry):
            numbered.append(entry)
            continue
        numbered.append(_with_order(entry, next_order))
        next_order += ORDER_STEP
    return sorted(numbered, key=lambda entry: entry.order)


def _default_key(entry: Page | Section) -> tuple[int, bool, str]:
    if isinstance(entry, Section):
        return (0, True, entry.dir.lower())
    return (entry.path.count("/"), not entry.is_index, entry.path.lower())


def _with_order[E: Page | Section](entry: E, order: int) -> E:
    return entry.model_copy(update={"order": order})


def _has_explicit_order(entry: Page | Section) -> bool:
    return isinstance(entry, Page) and entry.explicit_order


def _nav_shape(index: SiteIndex) -> tuple[str, list[dict[str, Any]]]:
    volatile = {"headings", "stamp"}
    shape = [
        entry.model_dump(exclude={"pages": {"__all__": volatile}})
        if isinstance(entry, Section)
        else entry.model_dump(exclude=volatile)
        for entry in index.nav
    ]
    return index.title, shape
