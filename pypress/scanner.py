"""I/O: find Markdown files below the docs root and guard paths against traversal."""

import logging
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

__all__ = ["has_markdown", "is_hidden", "safe_path", "scan"]

log = logging.getLogger(__name__)

_SKIPPED_DIRS = {"node_modules", "public"}
_MARKDOWN_SUFFIX = ".md"


def scan(root: Path) -> dict[str, str]:
    """``{relative posix path: text}`` of every visible Markdown file, sorted."""
    root = root.resolve()
    sources: dict[str, str] = {}
    for path in _markdown_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            log.debug("Skipping file removed during scan: %s", path)
            continue
        sources[path.relative_to(root).as_posix()] = text
    log.debug("Scanned %d Markdown files in %s", len(sources), root)
    return dict(sorted(sources.items()))


def has_markdown(root: Path) -> bool:
    """True as soon as one visible Markdown file is found."""
    return next(_markdown_files(root.resolve()), None) is not None


def safe_path(root: Path, relative: str) -> Path | None:
    """Resolved path of ``relative`` if it stays inside ``root``, else ``None``."""
    if "\x00" in relative or "\\" in relative:
        return None
    base = root.resolve()
    candidate = (base / relative.lstrip("/")).resolve()
    return candidate if candidate.is_relative_to(base) else None


def is_hidden(relative: str) -> bool:
    """True for paths pypress never serves: dot files/dirs, ``_*`` dirs, deps."""
    parts = PurePosixPath(relative).parts
    *directories, name = parts or ("",)
    return name.startswith(".") or any(
        part.startswith((".", "_")) or part == "node_modules" for part in directories
    )


def _markdown_files(root: Path) -> Iterator[Path]:
    for directory, dirnames, filenames in root.walk(follow_symlinks=False):
        dirnames[:] = sorted(name for name in dirnames if not _skip_dir(name))
        for name in filenames:
            path = directory / name
            if _is_markdown(path, root):
                yield path


def _skip_dir(name: str) -> bool:
    return name.startswith((".", "_")) or name in _SKIPPED_DIRS


def _is_markdown(path: Path, root: Path) -> bool:
    if path.name.startswith(".") or path.suffix != _MARKDOWN_SUFFIX:
        return False
    if path.is_symlink() and not path.resolve().is_relative_to(root):
        log.debug("Skipping symlink outside the docs root: %s", path)
        return False
    return path.is_file()
