"""Layout shell of one page as HTML, shared by the server and the static build.

The Markdown itself is embedded raw and rendered in the browser.
"""

import hashlib
import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jinja2

from pypress import __version__, nav, scanner, seo, theme
from pypress.icons import lucide_svg
from pypress.models import Page

__all__ = [
    "INDEX_SCRIPT",
    "SERVED",
    "STATIC_DIR",
    "Links",
    "asset_version",
    "embed_source",
    "environment",
    "render_page",
    "style_links",
]

log = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"
_SCRIPT_CLOSE = re.compile(r"</(script)", re.IGNORECASE)
_EVENTS_URL = "/_pypress/events"
_INDEX_JSON = "_pypress/index.json"
INDEX_SCRIPT = "_pypress/index.js"


@dataclass(frozen=True)
class Links:
    """How URLs are written into a page: served as is, or exported.

    ``pages`` holds the canonical page URLs of an exported site; ``None`` means
    the page is served by pypress and every link stays as it is. ``prefix``
    leads from the page to the site root (``../`` or the ``base``).
    """

    prefix: str = "/"
    pages: frozenset[str] | None = None

    @property
    def exported(self) -> bool:
        return self.pages is not None

    def href(self, link: str | None) -> str | None:
        if link is None or self.pages is None:
            return link
        return nav.export_href(link, prefix=self.prefix, pages=self.pages)

    def asset(self, path: str) -> str:
        """URL of a site file such as ``_pypress/static``."""
        return self.prefix + path.lstrip("/")

    @property
    def index_url(self) -> str:
        """Search index: a script when exported, so it loads from disk too."""
        return self.asset(INDEX_SCRIPT if self.exported else _INDEX_JSON)


SERVED = Links()


def environment() -> jinja2.Environment:
    return jinja2.Environment(
        loader=jinja2.PackageLoader("pypress", "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def asset_version(folder: Path) -> str:
    """Short fingerprint of every file below ``folder`` (paths, sizes, mtimes).

    Goes into the ``?v=`` of asset URLs, so a browser that cached an older
    file under a long ``max-age`` still fetches the new one.
    """
    digest = hashlib.sha256()
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    for path in files:
        stat = path.stat()
        digest.update(
            f"{path.relative_to(folder)}:{stat.st_size}:{stat.st_mtime_ns}\n".encode()
        )
    return digest.hexdigest()[:12]


def embed_source(markdown: str) -> str:
    """Make Markdown safe inside ``<script type="text/markdown">``.

    ``static/js/app.js`` reverses both replacements.
    """
    return _SCRIPT_CLOSE.sub(r"<\\/\1", markdown.replace("<!--", "<\\!--"))


def style_links(root: Path, settings: Mapping[str, Any], links: Links) -> list[str]:
    """URLs of the config's extra CSS files, versioned by modification time."""
    found: list[str] = []
    for style in nav.theme_styles(settings):
        if file := scanner.docs_file(root, style):
            found.append(f"{links.href('/' + style)}?v={file.stat().st_mtime_ns:x}")
        else:
            log.warning("Theme style %s not found", style)
    return found


def render_page(
    env: jinja2.Environment,
    config: Mapping[str, Any],
    page: Page | None,
    *,
    source: str,
    title: str,
    links: Links,
    assets: str,
    styles: list[str],
    meta: Mapping[str, Any] | None = None,
    kind: theme.Kind = "doc",
) -> str:
    view = theme.page_view(
        config,
        kind=kind,
        path=page.path if page else "",
        url=page.url if page else "/",
        title=title,
        meta=meta or {},
    )
    head = seo.head_tags(
        config,
        meta or {},
        title=view.html_title,
        url=None if kind == "not-found" else (page.url if page else "/"),
        html=links.exported,
        href=links.href,
    )
    context: Mapping[str, Any] = {
        "view": view,
        "head_tags": head,
        "page_path": page.path if page else "",
        "page_dir": page.path.rpartition("/")[0] if page else "",
        "source": embed_source(source),
        "theme_styles": styles,
        "asset_version": assets,
        "version": __version__,
        "lucide": lucide_svg,
        "href": links.href,
        "prefix": links.prefix,
        "static": links.asset("_pypress/static"),
        "index_url": links.index_url,
        "events_url": None if links.exported else _EVENTS_URL,
        "html_links": links.exported,
    }
    return env.get_template("layout.html.j2").render(context)
