"""I/O: write the docs site as static files (``pypress DOCS_DIR --build OUT``).

Every page is the layout shell the server sends, without live reload. Links
are relative (``../guide/x.html``), so the site works from any folder and from
disk; only ``404.html`` uses the ``base``, as hosts serve it at any depth.

On request the build also writes ``llms.txt`` and a Markdown copy of every page
it links to.
"""

import json
import logging
import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import jinja2

from pypress import config_file, nav, render, scanner, seo, theme
from pypress.markdown import split_frontmatter
from pypress.models import Page, Section, SiteIndex

__all__ = ["MARKER", "BuildError", "build_site"]

log = logging.getLogger(__name__)

MARKER = ".pypress-build"
_NO_JEKYLL = ".nojekyll"
_SITE_DIR = "_pypress"
_HOME = "/"
_ROBOTS = "robots.txt"
_LLMS = "llms.txt"
_ROOT_PAGES = "Pages"


class BuildError(Exception):
    """The output folder cannot be used."""


class _Writer:
    """Renders pages of one site with links relative to each page."""

    def __init__(
        self, root: Path, index: SiteIndex, settings: Mapping[str, Any]
    ) -> None:
        self._root = root
        self._settings = settings
        self._pages = frozenset(page.url for page in index.all_pages())
        self._config = theme.merge_config(nav.site_config(index), settings)
        self._env: jinja2.Environment = render.environment()
        self._assets = render.asset_version(render.STATIC_DIR)
        self.title = str(self._config.get("title") or index.title)
        self.site_url = seo.site_url(self._config)
        self.description = str(self._config.get("description") or "")

    def links(self, prefix: str) -> render.Links:
        return render.Links(prefix=prefix, pages=self._pages)

    def html(
        self,
        page: Page | None,
        prefix: str,
        *,
        source: str,
        title: str,
        meta: Mapping[str, Any] | None = None,
        kind: theme.Kind = "doc",
    ) -> str:
        links = self.links(prefix)
        return render.render_page(
            self._env,
            self._config,
            page,
            source=source,
            title=title,
            links=links,
            assets=self._assets,
            styles=render.style_links(self._root, self._settings, links),
            meta=meta,
            kind=kind,
        )


def build_site(
    root: Path,
    out: Path,
    index: SiteIndex,
    settings: Mapping[str, Any],
    *,
    llms_txt: bool = False,
) -> int:
    """Write the site of ``root`` into ``out``; returns the number of pages."""
    root, out = root.resolve(), out.resolve()
    _prepare(root, out)
    writer = _Writer(root, index, settings)
    count = 0
    urls: list[str] = []
    notes: dict[str, str] = {}
    for page in index.all_pages():
        path = scanner.safe_path(root, page.path)
        source = scanner.read(path) if path is not None else None
        if source is None:
            continue
        meta, _ = split_frontmatter(source)
        prefix = "../" * page.path.count("/")
        html = writer.html(page, prefix, source=source, title=page.title, meta=meta)
        _write(out / (page.path.removesuffix(".md") + ".html"), html)
        if llms_txt:
            _write(out / page.path, source)
            notes[page.path] = str(meta.get("description") or "")
        urls.append(page.url)
        count += 1
    if nav.find_page(index, _HOME) is None:
        overview = nav.overview_markdown(index, writer.title)
        html = writer.html(None, "", source=overview, title=writer.title)
        _write(out / "index.html", html)
        urls.insert(0, _HOME)
    not_found = writer.html(
        None, _base(settings), source="", title="404", kind="not-found"
    )
    _write(out / "404.html", not_found)
    _write_search_index(out, index, writer.links(""))
    _write_sitemap(out, writer.site_url, urls)
    _write(out / _ROBOTS, seo.robots_txt(writer.site_url))
    if llms_txt:
        _write_llms_txt(out, writer, index, notes)
    shutil.copytree(render.STATIC_DIR, out / _SITE_DIR / "static", dirs_exist_ok=True)
    _copy_docs_files(root, out)
    _write(out / _NO_JEKYLL, "")
    log.info("Built %d pages into %s", count, out)
    return count


def _base(settings: Mapping[str, Any]) -> str:
    base = nav.site_base(settings)
    if base is None:
        log.warning(
            "Ignoring invalid base %r in %s",
            settings.get("base"),
            config_file.CONFIG_FILE,
        )
        return "/"
    return base


def _prepare(root: Path, out: Path) -> None:
    """Make ``out`` an empty folder pypress owns, or refuse."""
    if root.is_relative_to(out):
        raise BuildError(f"{out} is the docs folder or contains it")
    if out.exists() and not out.is_dir():
        raise BuildError(f"{out} is not a folder")
    if out.is_dir() and any(out.iterdir()):
        if not (out / MARKER).is_file():
            raise BuildError(f"{out} is not empty and was not built by pypress")
        log.debug("Removing the previous build in %s", out)
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("", encoding="utf-8")


def _write_search_index(out: Path, index: SiteIndex, links: render.Links) -> None:
    """Search index as a script; its URLs are relative to the site root."""
    payload = nav.index_payload(index)
    for page in payload["pages"]:
        page["url"] = links.href(page["url"])
    data = json.dumps(payload, ensure_ascii=False)
    _write(out / render.INDEX_SCRIPT, f"window.pypressIndex = {data};\n")


def _write_sitemap(out: Path, site_url: str | None, urls: list[str]) -> None:
    """``sitemap.xml``, only when the config names the public URL of the site."""
    if site_url is None:
        return
    found = (seo.canonical_url(site_url, url, html=True) for url in urls)
    _write(out / seo.SITEMAP, seo.sitemap_xml(found))


def _write_llms_txt(
    out: Path, writer: _Writer, index: SiteIndex, notes: Mapping[str, str]
) -> None:
    """``llms.txt`` linking the Markdown copies of the pages listed in ``notes``.

    Links are public URLs when the config names one, else relative to the file.
    """

    def links(pages: list[Page]) -> list[seo.LlmsLink]:
        return [
            seo.LlmsLink(
                page.title,
                seo.canonical_url(writer.site_url or "", page.path, html=False),
                notes[page.path],
            )
            for page in pages
            if page.path in notes
        ]

    root_pages = [entry for entry in index.nav if isinstance(entry, Page)]
    sections = [(_ROOT_PAGES, links(root_pages))]
    sections.extend(
        (entry.title, links(entry.pages))
        for entry in index.nav
        if isinstance(entry, Section)
    )
    _write(out / _LLMS, seo.llms_txt(writer.title, writer.description, sections))


def _copy_docs_files(root: Path, out: Path) -> None:
    """Images and other files; ``public/`` lands at the root, docs files win."""
    files = scanner.assets(root / scanner.PUBLIC_DIR)
    files.update(scanner.assets(root))
    files.pop(config_file.CONFIG_FILE, None)
    for relative, source in files.items():
        if source.resolve().is_relative_to(out):
            continue
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        log.debug("Copied %s", relative)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    log.debug("Wrote %s", path)
