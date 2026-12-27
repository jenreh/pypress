"""Pure: search engine, social preview and LLM data (head tags, sitemap, llms.txt).

``sitemap.hostname`` of the site config is the public root URL of the site, with
its path (``https://example.com/docs/``). ``head`` entries have the VitePress
shape ``[tag, attributes, content?]``.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from html import escape
from typing import Any
from urllib.parse import quote, urlsplit
from xml.sax.saxutils import escape as xml_escape

__all__ = [
    "SITEMAP",
    "LlmsLink",
    "canonical_url",
    "head_tags",
    "llms_txt",
    "robots_txt",
    "site_url",
    "sitemap_xml",
]

SITEMAP = "sitemap.xml"

_HEAD_TAGS = ("meta", "link", "script", "style", "noscript")
_VOID_TAGS = ("meta", "link")
_ATTRIBUTE = re.compile(r"[A-Za-z_:][-\w:.]*")
_END_TAG = re.compile(r"</")
_IMAGE_KEYS = ("og:image", "twitter:image")
_PUBLIC = "public/"
_BRACKETS = re.compile(r"([\[\]])")


@dataclass(frozen=True)
class LlmsLink:
    """One page in ``llms.txt``."""

    title: str
    url: str
    note: str = ""


@dataclass(frozen=True)
class _Tag:
    name: str
    attrs: Mapping[str, str | bool]
    content: str = ""

    @property
    def key(self) -> str | None:
        """Tags with the same key replace each other."""
        if self.name == "meta":
            return _string(self.attrs.get("property") or self.attrs.get("name"))
        if self.name == "link" and self.attrs.get("rel") == "canonical":
            return "canonical"
        return None

    def html(self) -> str:
        attrs = "".join(
            f" {name}" if value is True else f' {name}="{escape(str(value))}"'
            for name, value in self.attrs.items()
        )
        if self.name in _VOID_TAGS:
            return f"<{self.name}{attrs}>"
        content = self.content
        if self.name == "script":
            content = _END_TAG.sub(r"<\\/", content)
        return f"<{self.name}{attrs}>{content}</{self.name}>"


def site_url(config: Mapping[str, Any]) -> str | None:
    """``sitemap.hostname`` with a trailing slash; None if unset or not a URL."""
    sitemap = config.get("sitemap")
    value = sitemap.get("hostname") if isinstance(sitemap, Mapping) else None
    if not isinstance(value, str):
        return None
    value = value.strip()
    try:
        parts = urlsplit(value)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    if parts.query or parts.fragment:
        return None
    return value.rstrip("/") + "/"


def canonical_url(root: str, url: str, *, html: bool) -> str:
    """Public URL of the page ``url``; ``html`` for the files of a static site."""
    path = quote(url.lstrip("/"))
    suffix = ".html" if html and path and not path.endswith("/") else ""
    return root + path + suffix


def head_tags(
    config: Mapping[str, Any],
    meta: Mapping[str, Any],
    *,
    title: str,
    url: str | None,
    html: bool,
    href: Callable[[str], str | None] = lambda link: link,
) -> list[str]:
    """HTML of the page's head entries, description, canonical and social tags.

    ``url`` is None for a page that must not be listed (404). Entries of
    ``head`` (config, then frontmatter) replace generated tags of the same name.
    """
    root = site_url(config)
    own = [*_head_entries(config.get("head")), *_head_entries(meta.get("head"))]
    generated: list[_Tag] = []
    if url is not None:
        canonical = canonical_url(root, url, html=html) if root else None
        generated = _generated(config, meta, title, canonical)
    if any(tag.key == "og:image" for tag in own):
        generated = [_large_card() if t.key == "twitter:card" else t for t in generated]
    tags: dict[object, _Tag] = {}
    for position, tag in enumerate([*generated, *own]):
        tags[tag.key or position] = tag
    return [_resolve(tag, root, href).html() for tag in tags.values()]


def robots_txt(root: str | None) -> str:
    """``robots.txt`` that allows everything and names the sitemap, if any."""
    sitemap = f"\nSitemap: {root}{SITEMAP}\n" if root else ""
    return f"User-agent: *\nAllow: /\n{sitemap}"


def sitemap_xml(urls: Iterable[str]) -> str:
    entries = "".join(f"<url><loc>{xml_escape(url)}</loc></url>\n" for url in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}</urlset>\n"
    )


def llms_txt(
    title: str,
    summary: str | None,
    sections: Iterable[tuple[str, Iterable[LlmsLink]]],
) -> str:
    """``llms.txt`` as described on llmstxt.org; sections without links are left out."""
    blocks = [f"# {_line(title)}"]
    if summary:
        blocks.append(f"> {_line(summary)}")
    for heading, links in sections:
        if items := "\n".join(map(_llms_item, links)):
            blocks.append(f"## {_line(heading)}")
            blocks.append(items)
    return "\n\n".join(blocks) + "\n"


def _llms_item(link: LlmsLink) -> str:
    title = _BRACKETS.sub(r"\\\1", _line(link.title))
    note = f": {_line(link.note)}" if link.note else ""
    return f"- [{title}]({link.url}){note}"


def _line(text: str) -> str:
    return " ".join(text.split())


def _generated(
    config: Mapping[str, Any],
    meta: Mapping[str, Any],
    title: str,
    canonical: str | None,
) -> list[_Tag]:
    description = _string(meta.get("description") or config.get("description"))
    tags: list[_Tag] = []
    if description:
        tags.append(_meta("name", "description", description))
    if canonical:
        tags.append(_Tag("link", {"rel": "canonical", "href": canonical}))
    properties = {
        "og:type": "website",
        "og:site_name": _string(config.get("title")),
        "og:title": title,
        "og:description": description,
        "og:url": canonical,
    }
    tags.extend(_meta("property", k, v) for k, v in properties.items() if v)
    cards = {
        "twitter:card": "summary",
        "twitter:title": title,
        "twitter:description": description,
    }
    tags.extend(_meta("name", k, v) for k, v in cards.items() if v)
    return tags


def _meta(attribute: str, key: str, content: str) -> _Tag:
    return _Tag("meta", {attribute: key, "content": content})


def _large_card() -> _Tag:
    return _meta("name", "twitter:card", "summary_large_image")


def _head_entries(value: Any) -> list[_Tag]:
    entries = value if isinstance(value, list) else []
    return [tag for entry in entries if (tag := _head_entry(entry))]


def _head_entry(entry: Any) -> _Tag | None:
    match entry:
        case [str(name), Mapping() as attrs, *rest] if name in _HEAD_TAGS:
            clean = {
                str(key): item if item is True else str(item)
                for key, item in attrs.items()
                if _ATTRIBUTE.fullmatch(str(key)) and item not in (None, False)
            }
            return _Tag(name, clean, str(rest[0]) if rest else "")
    return None


def _resolve(tag: _Tag, root: str | None, href: Callable[[str], str | None]) -> _Tag:
    """Root links as the page needs them; preview images need the full URL."""
    attrs = dict(tag.attrs)
    for name in ("href", "src"):
        if isinstance(link := attrs.get(name), str):
            attrs[name] = href(link) or link
    image = attrs.get("content")
    if root and tag.key in _IMAGE_KEYS and _is_root_link(image):
        attrs["content"] = root + str(image).lstrip("/").removeprefix(_PUBLIC)
    return _Tag(tag.name, attrs, tag.content)


def _is_root_link(value: object) -> bool:
    return isinstance(value, str) and value[:1] == "/" and value[:2] != "//"


def _string(value: Any) -> str | None:
    return value.strip() or None if isinstance(value, str) else None
