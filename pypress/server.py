"""Starlette app: pages, packaged assets, docs files, index JSON and live reload."""

import asyncio
import contextlib
import hashlib
import json
import logging
import re
from collections.abc import AsyncGenerator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jinja2
from sse_starlette import EventSourceResponse
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import (
    FileResponse,
    JSONResponse,
    RedirectResponse,
    Response,
)
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates
from starlette.types import Scope

from pypress import __version__, config_file, index_file, nav, scanner, theme, watcher
from pypress.icons import lucide_svg
from pypress.index import nav_changed
from pypress.markdown import split_frontmatter
from pypress.models import Page, SiteIndex

__all__ = ["Broadcaster", "asset_version", "create_app", "embed_source"]

log = logging.getLogger(__name__)

_STATIC_CACHE = "no-cache"
_STATIC_DIR = Path(__file__).parent / "static"
_SCRIPT_CLOSE = re.compile(r"</(script)", re.IGNORECASE)
_HOME = "/"
_PUBLIC_DIR = "public"


class Broadcaster:
    """Fan-out of live-reload events to every connected SSE client."""

    def __init__(self) -> None:
        self._queues: set[asyncio.Queue[dict[str, Any] | None]] = set()

    def publish(self, event: dict[str, Any]) -> None:
        for queue in self._queues:
            queue.put_nowait(event)

    def close(self) -> None:
        for queue in self._queues:
            queue.put_nowait(None)

    async def subscribe(self) -> AsyncGenerator[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self._queues.add(queue)
        try:
            while (event := await queue.get()) is not None:
                yield event
        finally:
            self._queues.discard(queue)


@dataclass
class _Site:
    root: Path
    index: SiteIndex
    # The user's ``pypress.json``; its keys win over the generated config.
    settings: dict[str, Any] = field(default_factory=dict)
    broadcaster: Broadcaster = field(default_factory=Broadcaster)
    assets: str = __version__

    def config(self) -> dict[str, Any]:
        return theme.merge_config(nav.site_config(self.index), self.settings)

    def title(self) -> str:
        return str(self.config().get("title") or self.index.title)

    def style_links(self) -> list[str]:
        """URLs of the config's extra CSS files, versioned by modification time."""
        links: list[str] = []
        for style in nav.theme_styles(self.settings):
            if file := _docs_file(self.root, style):
                links.append(f"/{style}?v={file.stat().st_mtime_ns:x}")
            else:
                log.warning("Theme style %s not found", style)
        return links

    async def refresh(self, paths: list[str]) -> None:
        """Reload the config if it changed, re-index if anything else did."""
        changed = config_file.CONFIG_FILE in paths
        if changed:
            self.settings = await asyncio.to_thread(config_file.load, self.root)
        if any(path != config_file.CONFIG_FILE for path in paths):
            fresh = await asyncio.to_thread(index_file.sync, self.root)
            changed = changed or nav_changed(self.index, fresh)
            self.index = fresh
        self.broadcaster.publish(
            {"type": "reload", "path": paths[0], "paths": paths, "navChanged": changed}
        )


class _CachedStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = _STATIC_CACHE
        return response


def create_app(root: Path, *, watch: bool = True) -> Starlette:
    root = root.resolve()
    site = _Site(
        root=root, index=SiteIndex(title=root.name), assets=asset_version(_STATIC_DIR)
    )

    @contextlib.asynccontextmanager
    async def lifespan(_app: Starlette) -> AsyncGenerator[None]:
        site.index = await asyncio.to_thread(index_file.sync, root)
        site.settings = await asyncio.to_thread(
            config_file.load_or_create, root, site.index
        )
        task = asyncio.create_task(watcher.watch(root, site.refresh)) if watch else None
        if task is not None:
            task.add_done_callback(_log_watcher_exit)
        try:
            yield
        finally:
            site.broadcaster.close()
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    app = Starlette(
        routes=[
            Route("/_pypress/index.json", _index_json),
            Route("/_pypress/events", _events),
            Mount(
                "/_pypress/static",
                app=_CachedStaticFiles(packages=[("pypress", "static")]),
            ),
            Route("/{path:path}", _content),
        ],
        lifespan=lifespan,
    )
    app.state.site = site
    app.state.templates = Jinja2Templates(env=_environment())
    return app


def _log_watcher_exit(task: asyncio.Task[None]) -> None:
    if not task.cancelled() and (error := task.exception()) is not None:
        log.error("File watcher stopped, live reload is off: %r", error)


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


async def _index_json(request: Request) -> JSONResponse:
    return JSONResponse(nav.index_payload(_site(request).index))


async def _events(request: Request) -> EventSourceResponse:
    return EventSourceResponse(_event_stream(_site(request).broadcaster))


async def _event_stream(broadcaster: Broadcaster) -> AsyncGenerator[dict[str, str]]:
    yield {"data": json.dumps({"type": "hello"})}
    async for event in broadcaster.subscribe():
        yield {"data": json.dumps(event)}


async def _content(request: Request) -> Response:
    site = _site(request)
    relative = request.path_params["path"]
    url = "/" + relative
    if page := nav.find_page(site.index, url):
        return await _page_response(request, page)
    if target := nav.redirect_target(site.index, url):
        return RedirectResponse(target)
    if file := _docs_file(site.root, relative):
        return FileResponse(file)
    if url == _HOME:
        return _render(
            request,
            None,
            source=nav.overview_markdown(site.index, site.title()),
            title=site.title(),
        )
    return _not_found(request)


async def _page_response(request: Request, page: Page) -> Response:
    path = scanner.safe_path(_site(request).root, page.path)
    if path is None or not path.is_file():
        return _not_found(request)
    source = await asyncio.to_thread(path.read_text, "utf-8", "replace")
    meta, _ = split_frontmatter(source)
    return _render(request, page, source=source, title=page.title, meta=meta)


def _docs_file(root: Path, relative: str) -> Path | None:
    """A non-Markdown file under the root, with the ``public/`` fallback."""
    if not relative or scanner.is_hidden(relative) or relative.endswith(".md"):
        return None
    for candidate in (relative, f"{_PUBLIC_DIR}/{relative}"):
        path = scanner.safe_path(root, candidate)
        if path is not None and path.is_file():
            return path
    return None


def _not_found(request: Request) -> Response:
    return _render(
        request, None, source="", title="404", kind="not-found", status_code=404
    )


def _render(
    request: Request,
    page: Page | None,
    *,
    source: str,
    title: str,
    meta: Mapping[str, Any] | None = None,
    kind: theme.Kind = "doc",
    status_code: int = 200,
) -> Response:
    site = _site(request)
    view = theme.page_view(
        site.config(),
        kind=kind,
        path=page.path if page else "",
        url=page.url if page else "/",
        title=title,
        meta=meta or {},
    )
    context: Mapping[str, Any] = {
        "view": view,
        "page_path": page.path if page else "",
        "page_dir": page.path.rpartition("/")[0] if page else "",
        "source": embed_source(source),
        "theme_styles": site.style_links(),
        "asset_version": site.assets,
        "version": __version__,
        "lucide": lucide_svg,
    }
    templates: Jinja2Templates = request.app.state.templates
    return templates.TemplateResponse(
        request, "layout.html.j2", dict(context), status_code=status_code
    )


def _environment() -> jinja2.Environment:
    return jinja2.Environment(
        loader=jinja2.PackageLoader("pypress", "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def _site(request: Request) -> _Site:
    return request.app.state.site
