"""Pure Markdown helpers: frontmatter, titles, headings and slugs.

The slug rule must stay identical to ``static/js/slug.js``; the shared cases live
in ``tests/fixtures/slugs.json``.
"""

import logging
import re
from dataclasses import dataclass
from typing import Any

import yaml

from pypress.models import Heading

__all__ = [
    "ParsedPage",
    "extract_headings",
    "humanize",
    "parse_page",
    "plain_text",
    "slugify",
    "split_frontmatter",
]

log = logging.getLogger(__name__)

_FRONTMATTER = re.compile(
    r"\A\ufeff?---[ \t]*\r?\n(?P<yaml>.*?)^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)",
    re.DOTALL | re.MULTILINE,
)
_FENCE_OPEN = re.compile(r"^ {0,3}(?P<fence>`{3,}|~{3,})")
_ATX_HEADING = re.compile(r"^ {0,3}(?P<hashes>#{1,6})(?:[ \t]+(?P<text>.*?))?[ \t]*$")
_CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+$")
_CODE_SPAN = re.compile(r"(`+)(.+?)\1", re.DOTALL)
_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])")
_HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
_STRONG_EM = re.compile(r"(\*{1,3})(?=\S)(.+?)(?<=\S)\1")
_UNDERSCORE_EM = re.compile(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)")
_STRIKE = re.compile(r"~~(.+?)~~")
_ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")
_NOT_SLUG_CHAR = re.compile(r"[^\w\s-]")
_WHITESPACE = re.compile(r"\s+")
_DASHES = re.compile(r"-{2,}")
_TOC_LEVELS = (2, 3)
_EMPTY_SLUG = "section"
_ACRONYM_MAX = 3
_MAX_INDENT = 3


@dataclass(frozen=True)
class ParsedPage:
    title: str | None
    h1: str | None
    order: int | None
    headings: tuple[Heading, ...]


def parse_page(text: str) -> ParsedPage:
    meta, body = split_frontmatter(text)
    h1 = _first_h1(body)
    return ParsedPage(
        title=_meta_title(meta) or h1,
        h1=h1,
        order=_meta_order(meta),
        headings=extract_headings(body),
    )


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return ``(metadata, body)``; broken YAML yields empty metadata."""
    match = _FRONTMATTER.match(text)
    if match is None:
        return {}, text
    body = text[match.end() :]
    try:
        meta = yaml.safe_load(match.group("yaml"))
    except yaml.YAMLError as error:
        log.warning("Ignoring invalid frontmatter: %s", error)
        return {}, body
    return (meta if isinstance(meta, dict) else {}), body


def extract_headings(body: str) -> tuple[Heading, ...]:
    """h2/h3 headings outside fenced code, with ids unique across all levels.

    Only top-level ATX headings (``## Title``) count. markdown-it also makes
    headings from setext lines and inside blockquotes or list items, and none
    inside HTML blocks; with such headings and repeated titles the browser's
    ``-1``/``-2`` suffixes can differ from these ids.
    """
    used: set[str] = set()
    headings: list[Heading] = []
    for level, raw in _atx_headings(body):
        heading_id = _unique(slugify(raw), used)
        if level in _TOC_LEVELS:
            headings.append(Heading(level=level, text=plain_text(raw), id=heading_id))
    return tuple(headings)


def slugify(text: str) -> str:
    slug = plain_text(text).lower()
    slug = _NOT_SLUG_CHAR.sub("", slug)
    slug = _WHITESPACE.sub("-", slug)
    slug = _DASHES.sub("-", slug).strip("-")
    return slug or _EMPTY_SLUG


def plain_text(text: str) -> str:
    """Strip inline Markdown and HTML tags; code span content stays literal."""
    parts: list[str] = []
    position = 0
    for match in _CODE_SPAN.finditer(text):
        parts.extend((_strip_inline(text[position : match.start()]), match.group(2)))
        position = match.end()
    parts.append(_strip_inline(text[position:]))
    return "".join(parts).strip()


def humanize(name: str) -> str:
    """``query-builder`` -> ``Query Builder``; short names like ``ogm`` -> ``OGM``."""
    words = name.replace("-", " ").replace("_", " ").split()
    if len(words) == 1 and len(name) <= _ACRONYM_MAX and name.isalpha():
        return name.upper()
    return " ".join(word.capitalize() for word in words) or name


def _strip_inline(text: str) -> str:
    text = _IMAGE.sub(r"\1", text)
    text = _LINK.sub(r"\1", text)
    text = _HTML_TAG.sub("", text)
    text = _STRONG_EM.sub(r"\2", text)
    text = _UNDERSCORE_EM.sub(r"\2", text)
    text = _STRIKE.sub(r"\1", text)
    return _ESCAPE.sub(r"\1", text)


def _atx_headings(body: str) -> list[tuple[int, str]]:
    headings: list[tuple[int, str]] = []
    fence: str | None = None
    for line in body.splitlines():
        if fence is not None:
            if _closes_fence(line, fence):
                fence = None
            continue
        if opened := _FENCE_OPEN.match(line):
            fence = opened.group("fence")
            continue
        if heading := _ATX_HEADING.match(line):
            text = _CLOSING_HASHES.sub("", heading.group("text") or "")
            headings.append((len(heading.group("hashes")), text.strip()))
    return headings


def _closes_fence(line: str, fence: str) -> bool:
    stripped = line.strip()
    return (
        len(line) - len(line.lstrip(" ")) <= _MAX_INDENT
        and len(stripped) >= len(fence)
        and set(stripped) == {fence[0]}
    )


def _first_h1(body: str) -> str | None:
    for level, raw in _atx_headings(body):
        if level == 1:
            return plain_text(raw) or None
    return None


def _meta_title(meta: dict[str, Any]) -> str | None:
    title = meta.get("title")
    return title.strip() or None if isinstance(title, str) else None


def _meta_order(meta: dict[str, Any]) -> int | None:
    order = meta.get("order")
    return order if isinstance(order, int) and not isinstance(order, bool) else None


def _unique(slug: str, used: set[str]) -> str:
    candidate = slug
    counter = 0
    while candidate in used:
        counter += 1
        candidate = f"{slug}-{counter}"
    used.add(candidate)
    return candidate
