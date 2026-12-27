"""Command line: ``pypress DOCS_DIR`` serves a folder of Markdown files."""

import asyncio
import logging
import socket
import webbrowser
from pathlib import Path
from typing import Annotated, Any, override

import typer
import uvicorn
from rich.logging import RichHandler

from pypress import __version__, build, config_file, index_file, scanner
from pypress.index_file import INDEX_FILE
from pypress.models import SiteIndex
from pypress.server import create_app

__all__ = ["app", "find_free_port"]

log = logging.getLogger("pypress")

app = typer.Typer(add_completion=False, rich_markup_mode=None)

_PORT_ATTEMPTS = 20
_LOG_LEVELS = ("debug", "info", "warning", "error")


def find_free_port(host: str, start: int, attempts: int = _PORT_ATTEMPTS) -> int:
    """First port from ``start`` on that can be bound on ``host``.

    Probes with ``SO_REUSEADDR`` like uvicorn, so a port in TIME_WAIT after a
    restart still counts as free.
    """
    for port in range(start, start + attempts):
        with socket.socket(_family(host), socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
            except OSError:
                log.debug("Port %d is busy", port)
                continue
            return port
    raise typer.BadParameter(f"no free port in {start}-{start + attempts - 1}")


def _family(host: str) -> socket.AddressFamily:
    return socket.AF_INET6 if ":" in host else socket.AF_INET


class _Server(uvicorn.Server):
    """uvicorn server that opens the browser once the socket is bound."""

    def __init__(self, config: uvicorn.Config, open_url: str | None) -> None:
        super().__init__(config)
        self._open_url = open_url

    @override
    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self.started and self._open_url:
            await asyncio.to_thread(webbrowser.open, self._open_url)


def _version(value: bool) -> None:
    if value:
        typer.echo(f"pypress {__version__}")
        raise typer.Exit


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(show_path=False, rich_tracebacks=True)],
        force=True,
    )


def _check_docs(root: Path) -> None:
    if not root.is_dir():
        log.error("Docs folder not found: %s", root)
        raise typer.Exit(code=2)
    if not scanner.has_markdown(root):
        log.error("No Markdown files found in %s", root)
        raise typer.Exit(code=1)


@app.command()
def main(
    docs_dir: Annotated[
        Path, typer.Argument(help="Folder with Markdown files.", show_default=True)
    ] = Path(),
    *,
    host: Annotated[str, typer.Option(help="Interface to bind.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Port; the next free one if busy.")] = 8000,
    open_browser: Annotated[
        bool, typer.Option("--open/--no-open", help="Open the browser.")
    ] = True,
    watch: Annotated[
        bool, typer.Option("--watch/--no-watch", help="Live reload on changes.")
    ] = True,
    index_only: Annotated[
        bool, typer.Option("--index-only", help="Write the page index and exit.")
    ] = False,
    build_dir: Annotated[
        Path | None,
        typer.Option(
            "--build", metavar="OUT", help="Write a static site to OUT and exit."
        ),
    ] = None,
    llms_txt: Annotated[
        bool,
        typer.Option(
            "--llms-txt",
            help="With --build, also write llms.txt and Markdown copies of the pages.",
        ),
    ] = False,
    log_level: Annotated[
        str, typer.Option(help="debug, info, warning or error.")
    ] = "info",
    _show_version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version, is_eager=True, help="Show the version."
        ),
    ] = False,
) -> None:
    """Serve DOCS_DIR as a documentation site, rendered in the browser."""
    log_level = log_level.lower()
    if log_level not in _LOG_LEVELS:
        raise typer.BadParameter(f"choose one of {', '.join(_LOG_LEVELS)}")
    if index_only and build_dir is not None:
        raise typer.BadParameter("use either --index-only or --build")
    if llms_txt and build_dir is None:
        raise typer.BadParameter("--llms-txt needs --build")
    _configure_logging(log_level)
    root = docs_dir.resolve()
    _check_docs(root)
    site = index_file.sync(root)
    settings = config_file.load_or_create(root, site)
    if not (root / "index.md").is_file():
        log.warning("No index.md in %s; the home page shows an overview", root)
    if index_only:
        log.info("Indexed %d pages into %s", len(site.all_pages()), root / INDEX_FILE)
        return
    if build_dir is not None:
        _build(root, build_dir, site, settings, llms_txt=llms_txt)
        return
    free_port = find_free_port(host, port)
    if free_port != port:
        log.info("Port %d is busy, using %d", port, free_port)
    _serve(
        root,
        host=host,
        port=free_port,
        open_browser=open_browser,
        watch=watch,
        level=log_level,
    )


def _build(
    root: Path,
    out: Path,
    site: SiteIndex,
    settings: dict[str, Any],
    *,
    llms_txt: bool,
) -> None:
    try:
        build.build_site(root, out, site, settings, llms_txt=llms_txt)
    except build.BuildError as error:
        log.error("Cannot build: %s", error)
        raise typer.Exit(code=2) from error


def _serve(
    root: Path, *, host: str, port: int, open_browser: bool, watch: bool, level: str
) -> None:
    url = f"http://{host}:{port}/" if ":" not in host else f"http://[{host}]:{port}/"
    log.info("Serving %s at %s", root, url)
    config = uvicorn.Config(
        create_app(root, watch=watch),
        host=host,
        port=port,
        log_config=None,
        log_level=level,
        access_log=level == "debug",
    )
    _Server(config, url if open_browser else None).run()
