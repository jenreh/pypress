"""I/O: watch the docs root and report relevant changes, debounced."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path

from watchfiles import Change, awatch

from pypress import scanner
from pypress.config_file import CONFIG_FILE

__all__ = ["DEBOUNCE_MS", "relevant_paths", "watch"]

log = logging.getLogger(__name__)

DEBOUNCE_MS = 200
_WATCHED_SUFFIXES = {
    ".md",
    ".css",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".webp",
    ".avif",
    ".ico",
}

type ChangeHandler = Callable[[list[str]], Awaitable[None]]


def relevant_paths(root: Path, changes: Iterable[tuple[Change, str]]) -> list[str]:
    """Sorted relative paths of changed config, Markdown, style and image files."""
    base = root.resolve()
    paths = {_relative(base, raw) for _, raw in changes}
    return sorted(path for path in paths if path is not None and _is_relevant(path))


async def watch(
    root: Path, on_change: ChangeHandler, stop_event: asyncio.Event | None = None
) -> None:
    """Call ``on_change`` with the changed paths until cancelled or stopped."""
    log.debug("Watching %s", root)
    async for changes in awatch(
        root, debounce=DEBOUNCE_MS, stop_event=stop_event, watch_filter=None
    ):
        paths = relevant_paths(root, changes)
        if not paths:
            continue
        log.debug("Changed: %s", paths)
        try:
            await on_change(paths)
        except Exception:
            log.exception("Handling file changes failed")


def _relative(base: Path, raw: str) -> str | None:
    path = Path(raw)
    if not path.is_relative_to(base):
        path = path.resolve()
    return path.relative_to(base).as_posix() if path.is_relative_to(base) else None


def _is_relevant(relative: str) -> bool:
    return relative == CONFIG_FILE or (
        not scanner.is_hidden(relative)
        and Path(relative).suffix.lower() in _WATCHED_SUFFIXES
    )
