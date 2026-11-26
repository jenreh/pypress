"""Pure: build the site index from page sources and merge it with the stored one."""

from collections.abc import Mapping, Sequence
from pathlib import PurePath
from typing import Any

from pypress.markdown import ParsedPage, humanize, parse_page
from pypress.models import Page, Section, SiteIndex

__all__ = ["ORDER_STEP", "build", "default_site_name", "merge", "nav_changed"]

ORDER_STEP = 10
_GENERIC_DOC_DIRS = {"doc", "docs", "documentation"}
_ROOT_INDEX = "index.md"


def build(sources: Mapping[str, str], fallback_title: str) -> SiteIndex:
    """Fresh index from ``{relative posix path: markdown text}``."""
    parsed = {path: parse_page(text) for path, text in sources.items()}
    pages = [_page(path, page) for path, page in parsed.items()]
    root_pages: list[Page | Section] = [p for p in pages if "/" not in p.path]
    sections = _sections([p for p in pages if "/" in p.path])
    return SiteIndex(
        title=_site_title(parsed, fallback_title),
        nav=_numbered([*root_pages, *sections]),
    )


def merge(fresh: SiteIndex, stored: SiteIndex | None) -> SiteIndex:
    """Keep user-owned keys of entries that still exist; refresh the rest."""
    if stored is None:
        return fresh
    return SiteIndex(title=stored.title, nav=_merge_entries(fresh.nav, stored.nav))


def nav_changed(old: SiteIndex, new: SiteIndex) -> bool:
    """True when anything but headings differs."""
    return _nav_shape(old) != _nav_shape(new)


def default_site_name(folder: PurePath) -> str:
    """Folder name; for generic names like ``docs`` the parent's name."""
    if folder.name.lower() in _GENERIC_DOC_DIRS and folder.parent.name:
        return folder.parent.name
    return folder.name or "Documentation"


def _page(path: str, parsed: ParsedPage) -> Page:
    stem = PurePath(path).stem
    return Page(
        path=path,
        title=parsed.title or humanize(stem),
        order=parsed.order or 0,
        explicit_order=parsed.order is not None,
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


def _merge_entries[E: Page | Section](
    fresh: Sequence[E], stored: Sequence[Page | Section]
) -> list[E]:
    known = {_key(entry): entry for entry in stored}
    kept = [
        _keep_user_keys(entry, known[_key(entry)])
        for entry in fresh
        if _key(entry) in known
    ]
    added = [entry for entry in fresh if _key(entry) not in known]
    next_order = _next_step(kept)
    for entry in added:
        if not _has_explicit_order(entry):
            entry = _with_order(entry, next_order)
            next_order += ORDER_STEP
        kept.append(entry)
    return sorted(kept, key=lambda entry: entry.order)


def _keep_user_keys[E: Page | Section](fresh: E, stored: Page | Section) -> E:
    update: dict[str, Any] = {
        "title": stored.title,
        "order": stored.order,
        "hidden": stored.hidden,
    }
    if isinstance(fresh, Section) and isinstance(stored, Section):
        update["pages"] = _merge_entries(fresh.pages, stored.pages)
    return fresh.model_copy(update=update)


def _next_step(entries: Sequence[Page | Section]) -> int:
    highest = max((entry.order for entry in entries), default=0)
    return (highest // ORDER_STEP + 1) * ORDER_STEP


def _with_order[E: Page | Section](entry: E, order: int) -> E:
    return entry.model_copy(update={"order": order})


def _has_explicit_order(entry: Page | Section) -> bool:
    return isinstance(entry, Page) and entry.explicit_order


def _key(entry: Page | Section) -> tuple[str, str]:
    if isinstance(entry, Section):
        return ("section", entry.dir)
    return ("page", entry.path)


def _nav_shape(index: SiteIndex) -> tuple[str, list[dict[str, Any]]]:
    shape = [
        entry.model_dump(exclude={"pages": {"__all__": {"headings"}}})
        if isinstance(entry, Section)
        else entry.model_dump(exclude={"headings"})
        for entry in index.nav
    ]
    return index.title, shape
