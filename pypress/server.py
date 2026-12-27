"""Starlette app: pages, packaged assets, docs files, index JSON and live reload."""

import asyncio
import contextlib
import json
import logging
from collections.abc import AsyncGenerator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sse_starlette import EventSourceResponse
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    Response,
)
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from pypress import (
    __version__,
    config_file,
    index_file,
    nav,
    render,
    scanner,
    theme,
    watcher,
)
from pypress.index import nav_changed
from pypress.markdown import split_frontmatter
from pypress.models import Page, SiteIndex
from pypress.render import asset_version, embed_source

__all__ = ["Broadcaster", "asset_version", "create_app", "embed_source"]

log = logging.getLogger(__name__)

_STATIC_CACHE = "no-cache"
_HOME = "/"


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
        settings = config_file.without_dead_links(self.root, self.index, self.settings)
        return theme.merge_config(nav.site_config(self.index), settings)

    def title(self) -> str:
        return str(self.config().get("title") or self.index.title)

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
        root=root,
        index=SiteIndex(title=root.name),
        assets=asset_version(render.STATIC_DIR),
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
    app.state.env = render.environment()
    return app


def _log_watcher_exit(task: asyncio.Task[None]) -> None:
    if not task.cancelled() and (error := task.exception()) is not None:
        log.error("File watcher stopped, live reload is off: %r", error)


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
    if file := scanner.docs_file(site.root, relative):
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
    html = render.render_page(
        request.app.state.env,
        site.config(),
        page,
        source=source,
        title=title,
        links=render.SERVED,
        assets=site.assets,
        styles=render.style_links(site.root, site.settings, render.SERVED),
        meta=meta,
        kind=kind,
    )
    return HTMLResponse(html, status_code=status_code)


def _site(request: Request) -> _Site:
    return request.app.state.site
