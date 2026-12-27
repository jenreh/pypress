"""Pure: resolve the site config into the view data of one page.

Follows the default theme: ``themeConfig.nav`` (links and flyout
groups), ``themeConfig.sidebar`` (array or multi-sidebar by path prefix),
prev/next links from the flat sidebar, outline levels, footer, social links,
and the frontmatter switches ``layout``, ``sidebar``, ``aside``, ``outline``,
``prev``, ``next``, ``footer`` and ``pageClass``.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import unquote

__all__ = [
    "Feature",
    "Image",
    "MenuItem",
    "PageView",
    "Pager",
    "SidebarItem",
    "SocialLink",
    "is_active",
    "merge_config",
    "normalize",
    "page_view",
    "prune_links",
    "resolve_sidebar",
]

Kind = Literal["home", "doc", "page", "not-found"]

_HASH_OR_QUERY = re.compile(r"[?#].*$")
_INDEX_OR_EXT = re.compile(r"(?:(^|/)index)?(?:\.(?:md|html))?$")
_EXTERNAL = re.compile(r"^(?:[a-z]+:|//)", re.IGNORECASE)
_MAX_SIDEBAR_DEPTH = 5
_DEFAULT_OUTLINE = (2, 2)
_DEEP_OUTLINE = (2, 6)
_LUCIDE = "lucide:"


@dataclass(frozen=True)
class Image:
    src: str | None = None
    alt: str = ""
    light: str | None = None
    dark: str | None = None


@dataclass(frozen=True)
class MenuItem:
    text: str
    link: str | None = None
    items: tuple[MenuItem, ...] = ()
    active: bool = False
    current: bool = False
    target: str | None = None
    rel: str | None = None


@dataclass(frozen=True)
class SidebarItem:
    text: str | None
    link: str | None
    items: tuple[SidebarItem, ...]
    depth: int
    active: bool
    has_active: bool
    collapsible: bool
    collapsed: bool

    @property
    def text_tag(self) -> str:
        return f"h{self.depth + 2}" if self.items else "p"

    @property
    def section_tag(self) -> str:
        return "section" if self.text and self.text_tag != "p" else "div"


@dataclass(frozen=True)
class Pager:
    text: str
    link: str


@dataclass(frozen=True)
class SocialLink:
    link: str
    label: str
    icon: str | None = None
    svg: str | None = None
    lucide: str | None = None


@dataclass(frozen=True)
class Feature:
    title: str
    details: str | list[str] | None
    icon_html: str | None
    icon_image: Image | None
    link: str | None
    link_text: str | None
    lucide: str | None = None


@dataclass(frozen=True)
class PageView:
    kind: Kind
    html_title: str
    site_title: str
    show_site_title: bool
    logo: Image | None
    nav: tuple[MenuItem, ...]
    social_links: tuple[SocialLink, ...]
    sidebar: tuple[SidebarItem, ...]
    aside: bool
    aside_left: bool
    outline: tuple[int, int] | None
    prev: Pager | None
    next: Pager | None
    footer_message: str | None
    footer_copyright: str | None
    appearance: bool | str
    line_numbers: bool
    table_wrapper: tuple[str, str] = ("", "")
    page_class: str | None = None
    hero: Mapping[str, Any] = field(default_factory=dict)
    hero_image: Image | None = None
    features: tuple[Feature, ...] = ()
    labels: dict[str, str] = field(default_factory=dict)

    @property
    def has_sidebar(self) -> bool:
        return bool(self.sidebar)

    @property
    def features_grid(self) -> str:
        count = len(self.features)
        if count in (2, 3):
            return f"grid-{count}"
        if count and count % 3 == 0:
            return "grid-6"
        return "grid-4" if count > 3 else ""


def merge_config(generated: Mapping[str, Any], loaded: Mapping[str, Any]) -> dict:
    """Generated site config overlaid by the ``theme`` block (its keys win)."""
    merged = {**generated, **{k: v for k, v in loaded.items() if v is not None}}
    merged["themeConfig"] = {
        **_mapping(generated.get("themeConfig")),
        **_mapping(loaded.get("themeConfig")),
    }
    merged["markdown"] = {
        **_mapping(generated.get("markdown")),
        **_mapping(loaded.get("markdown")),
    }
    return merged


def prune_links(
    config: Mapping[str, Any], exists: Callable[[str], bool]
) -> dict[str, Any]:
    """``config`` without nav and sidebar links for which ``exists`` is false.

    Groups and sidebars left empty go too. Items with a ``target`` stay: they
    may point outside the docs.
    """
    pruned = dict(config)
    theme = dict(_mapping(config.get("themeConfig")))
    if isinstance(nav := theme.get("nav"), list):
        theme["nav"] = _live_items(nav, "", exists)
    sidebar = theme.get("sidebar")
    if isinstance(sidebar, list):
        theme["sidebar"] = _live_items(sidebar, "", exists)
    elif isinstance(sidebar, Mapping):
        live = {key: _live_sidebar(entry, exists) for key, entry in sidebar.items()}
        theme["sidebar"] = {
            key: entry for key, entry in live.items() if entry or not sidebar[key]
        }
    if theme:
        pruned["themeConfig"] = theme
    return pruned


def normalize(path: str) -> str:
    """Normalize a link: drop hash/query, ``index`` and ``.md``/``.html``."""
    try:
        path = unquote(path)
    except ValueError:  # pragma: no cover - unquote is lenient
        pass
    return _INDEX_OR_EXT.sub(r"\1", _HASH_OR_QUERY.sub("", path), count=1)


def is_active(current: str, match: str | None, *, regex: bool = False) -> bool:
    """Is a page URL active against a link or ``activeMatch``."""
    if not match:
        return False
    current = normalize("/" + current.lstrip("/"))
    if regex:
        return re.search(match, current) is not None
    return normalize(match) == current


def resolve_sidebar(sidebar: Any, path: str, url: str) -> tuple[SidebarItem, ...]:
    """Sidebar items for the page at ``path`` (``ogm/x.md``) with active flags."""
    items = _sidebar_for(sidebar, "/" + path.lstrip("/"))
    return tuple(_sidebar_item(group, 0, url, base) for group, base in _groups(items))


def page_view(
    config: Mapping[str, Any],
    *,
    kind: Kind,
    path: str,
    url: str,
    title: str,
    meta: Mapping[str, Any],
) -> PageView:
    """Everything ``layout.html.j2`` needs to draw one page."""
    theme = _mapping(config.get("themeConfig"))
    site_title = _text(config.get("title")) or "pypress"
    if kind == "doc" and meta.get("layout") in ("home", "page"):
        kind = meta["layout"]
    sidebar = (
        resolve_sidebar(theme.get("sidebar"), path, url)
        if kind in ("doc", "page") and meta.get("sidebar") is not False
        else ()
    )
    prev, next_ = _pagers(sidebar, url, theme, meta) if kind == "doc" else (None, None)
    footer = _mapping(theme.get("footer"))
    show_footer = bool(footer) and meta.get("footer") is not False
    aside = meta.get("aside", True)
    hero = _mapping(meta.get("hero")) if kind == "home" else {}
    return PageView(
        kind=kind,
        html_title=_html_title(title, site_title, meta, config),
        site_title=_text(theme.get("siteTitle")) or site_title,
        show_site_title=theme.get("siteTitle") is not False,
        logo=_image(theme.get("logo")),
        nav=tuple(_menu_item(item, url) for item in _list(theme.get("nav"))),
        social_links=tuple(_social(item) for item in _list(theme.get("socialLinks"))),
        sidebar=sidebar,
        aside=kind == "doc" and aside is not False,
        aside_left=aside == "left",
        outline=_outline(meta.get("outline", theme.get("outline"))),
        prev=prev,
        next=next_,
        footer_message=_text(footer.get("message")) if show_footer else None,
        footer_copyright=_text(footer.get("copyright")) if show_footer else None,
        appearance=_appearance(config.get("appearance")),
        line_numbers=bool(_mapping(config.get("markdown")).get("lineNumbers")),
        table_wrapper=_table_wrapper(config),
        page_class=_text(meta.get("pageClass")),
        hero=hero,
        hero_image=_image(hero.get("image")),
        features=tuple(_feature(f) for f in _list(meta.get("features")))
        if kind == "home"
        else (),
        labels=_labels(theme),
    )


# ── dead links ─────────────────────────────────────────────────────────────


def _live_sidebar(entry: Any, exists: Callable[[str], bool]) -> Any:
    if isinstance(entry, list):
        return _live_items(entry, "", exists)
    return _live_item(entry, "", exists)


def _live_items(
    items: list[Any], base: str, exists: Callable[[str], bool]
) -> list[Any]:
    live = ((item, _live_item(item, base, exists)) for item in items)
    return [kept for item, kept in live if kept is not None or item is None]


def _live_item(item: Any, base: str, exists: Callable[[str], bool]) -> Any:
    """``item`` without dead links; None when nothing is left to click."""
    if not isinstance(item, Mapping):
        return item
    base = _text(item.get("base")) or base
    live = dict(item)
    link = _join(base, _text(item.get("link")))
    if link and not item.get("target") and not exists(link):
        del live["link"]
    if children := _list(item.get("items")):
        live["items"] = _live_items(children, base, exists)
        if not live["items"]:
            del live["items"]
    if live != item and not live.get("link") and not live.get("items"):
        return None
    return live


# ── sidebar ────────────────────────────────────────────────────────────────


def _sidebar_for(sidebar: Any, path: str) -> list[tuple[Any, str]]:
    if isinstance(sidebar, list):
        return [(item, "") for item in sidebar]
    if not isinstance(sidebar, Mapping):
        return []
    keys = sorted(sidebar, key=lambda key: -len(str(key).split("/")))
    key = next((k for k in keys if path.startswith("/" + str(k).lstrip("/"))), None)
    if key is None:
        return []
    entry = sidebar[key]
    if isinstance(entry, Mapping):
        base = _text(entry.get("base")) or ""
        return [(item, base) for item in _list(entry.get("items"))]
    return [(item, "") for item in _list(entry)]


def _groups(items: list[tuple[Any, str]]) -> list[tuple[Mapping[str, Any], str]]:
    """Sidebar groups: loose links share an untitled group."""
    groups: list[tuple[Mapping[str, Any], str]] = []
    loose: list[Any] | None = None
    for item, base in items:
        if not isinstance(item, Mapping):
            continue
        if "items" in item:
            groups.append((item, base))
            loose = None
            continue
        if loose is None:
            loose = []
            groups.append(({"items": loose}, base))
        loose.append(item)
    return groups


def _sidebar_item(
    item: Mapping[str, Any], depth: int, url: str, base: str
) -> SidebarItem:
    base = _text(item.get("base")) or base
    link = _join(base, _text(item.get("link")))
    children = tuple(
        _sidebar_item(child, depth + 1, url, base)
        for child in _list(item.get("items"))
        if isinstance(child, Mapping) and depth + 1 <= _MAX_SIDEBAR_DEPTH
    )
    active = is_active(url, link)
    has_active = active or any(child.has_active for child in children)
    collapsed_value = item.get("collapsed")
    collapsible = collapsed_value is not None and bool(children)
    return SidebarItem(
        text=_text(item.get("text")),
        link=link,
        items=children,
        depth=depth,
        active=active,
        has_active=has_active,
        collapsible=collapsible,
        collapsed=collapsible and bool(collapsed_value) and not has_active,
    )


def _flat_links(items: Sequence[SidebarItem]) -> list[SidebarItem]:
    links: list[SidebarItem] = []
    for item in items:
        if item.text and item.link:
            links.append(item)
        links.extend(_flat_links(item.items))
    return links


def _pagers(
    sidebar: Sequence[SidebarItem],
    url: str,
    theme: Mapping[str, Any],
    meta: Mapping[str, Any],
) -> tuple[Pager | None, Pager | None]:
    links = _flat_links(sidebar)
    index = next((i for i, item in enumerate(links) if item.active), None)
    doc_footer = _mapping(theme.get("docFooter"))
    pagers: list[Pager | None] = []
    for key, offset in (("prev", -1), ("next", 1)):
        neighbour = None
        if index is not None and 0 <= index + offset < len(links):
            neighbour = links[index + offset]
        pagers.append(_pager(neighbour, meta.get(key), doc_footer.get(key)))
    return pagers[0], pagers[1]


def _pager(
    neighbour: SidebarItem | None, override: Any, theme_value: Any
) -> Pager | None:
    if override is False or (theme_value is False and override is None):
        return None
    if isinstance(override, Mapping):
        link = _text(override.get("link")) or (neighbour.link if neighbour else None)
        text = _text(override.get("text")) or (neighbour.text if neighbour else None)
        return Pager(text, link) if text and link else None
    if neighbour is None or neighbour.link is None or neighbour.text is None:
        return None
    text = override if isinstance(override, str) and override else neighbour.text
    return Pager(text, neighbour.link)


# ── nav, social, images ────────────────────────────────────────────────────


def _menu_item(item: Any, url: str) -> MenuItem:
    item = _mapping(item)
    children = tuple(_menu_item(child, url) for child in _list(item.get("items")))
    link = _text(item.get("link"))
    match = _text(item.get("activeMatch"))
    if match:
        active = is_active(url, match, regex=True)
    elif link:
        active = is_active(url, link)
    else:
        active = any(child.active for child in children)
    return MenuItem(
        text=_text(item.get("text")) or "",
        link=link,
        items=children,
        active=active,
        current=bool(link) and is_active(url, link),
        target=_text(item.get("target")),
        rel=_text(item.get("rel")),
    )


def _social(item: Any) -> SocialLink:
    item = _mapping(item)
    icon = item.get("icon")
    lucide = _lucide(icon)
    name = icon if isinstance(icon, str) and lucide is None else None
    svg = _text(_mapping(icon).get("svg"))
    label = _text(item.get("ariaLabel")) or name or lucide or ""
    return SocialLink(
        link=_text(item.get("link")) or "#",
        label=label,
        icon=name,
        svg=svg,
        lucide=lucide,
    )


def _image(value: Any) -> Image | None:
    if isinstance(value, str) and value:
        return Image(src=value)
    if not isinstance(value, Mapping):
        return None
    alt = _text(value.get("alt")) or ""
    if src := _text(value.get("src")):
        return Image(src=src, alt=alt)
    light, dark = _image(value.get("light")), _image(value.get("dark"))
    if light is None and dark is None:
        return None
    return Image(
        alt=alt,
        light=light.src if light else None,
        dark=dark.src if dark else None,
    )


def _feature(value: Any) -> Feature:
    value = _mapping(value)
    icon = value.get("icon")
    lucide = _lucide(icon)
    details = value.get("details")
    return Feature(
        title=_text(value.get("title")) or "",
        details=[str(d) for d in details]
        if isinstance(details, list)
        else _text(details),
        icon_html=icon if isinstance(icon, str) and lucide is None else None,
        icon_image=_image(icon) if isinstance(icon, Mapping) else None,
        link=_text(value.get("link")),
        link_text=_text(value.get("linkText")),
        lucide=lucide,
    )


# ── small helpers ──────────────────────────────────────────────────────────


def _lucide(icon: Any) -> str | None:
    """``"lucide:rocket"`` -> ``"rocket"``; anything else -> None."""
    if isinstance(icon, str) and icon.startswith(_LUCIDE):
        return icon.removeprefix(_LUCIDE).strip() or None
    return None


def _outline(value: Any) -> tuple[int, int] | None:
    if value is False:
        return None
    if isinstance(value, Mapping):
        value = value.get("level", 2)
    if value == "deep":
        return _DEEP_OUTLINE
    if isinstance(value, int) and not isinstance(value, bool):
        return (value, value)
    if (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(v, int) for v in value)
    ):
        return (value[0], value[1])
    return _DEFAULT_OUTLINE


def _labels(theme: Mapping[str, Any]) -> dict[str, str]:
    outline = _mapping(theme.get("outline"))
    doc_footer = _mapping(theme.get("docFooter"))
    return {
        "outline": _text(outline.get("label"))
        or _text(theme.get("outlineTitle"))
        or "On this page",
        "prev": _text(doc_footer.get("prev")) or "Previous page",
        "next": _text(doc_footer.get("next")) or "Next page",
        "menu": _text(theme.get("sidebarMenuLabel")) or "Menu",
        "top": _text(theme.get("returnToTopLabel")) or "Return to top",
        "appearance": _text(theme.get("darkModeSwitchLabel")) or "Appearance",
        "skip": _text(theme.get("skipToContentLabel")) or "Skip to content",
    }


def _html_title(
    title: str, site_title: str, meta: Mapping[str, Any], config: Mapping[str, Any]
) -> str:
    """Browser tab title from page title, site title and ``titleTemplate``."""
    title = title or site_title
    template = meta.get("titleTemplate", config.get("titleTemplate"))
    if isinstance(template, str) and ":title" in template:
        return template.replace(":title", title)
    if template is False:
        suffix = ""
    elif template is None or template is True:
        suffix = f" | {site_title}"
    else:
        suffix = "" if template == site_title else f" | {template}"
    return title if title == suffix[3:] else title + suffix


def _table_wrapper(config: Mapping[str, Any]) -> tuple[str, str]:
    """HTML around tables from ``markdown.tableWrapper`` (``before``, ``after``)."""
    wrapper = _mapping(_mapping(config.get("markdown")).get("tableWrapper"))
    return (_text(wrapper.get("before")) or "", _text(wrapper.get("after")) or "")


def _appearance(value: Any) -> bool | str:
    if value is False:
        return False
    return value if value in ("dark", "force-dark", "force-auto") else True


def _join(base: str, link: str | None) -> str | None:
    if link is None or not base or _EXTERNAL.match(link):
        return link
    return base.rstrip("/") + "/" + link.lstrip("/")


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _text(value: Any) -> str | None:
    if isinstance(value, bool) or value is None:
        return None
    return str(value) if isinstance(value, (str, int, float)) else None
