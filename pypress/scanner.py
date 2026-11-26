"""I/O: find Markdown files below the docs root and guard paths against traversal."""

import logging
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

__all__ = [
    "PUBLIC_DIR",
    "assets",
    "docs_file",
    "files",
    "has_markdown",
    "is_hidden",
    "read",
    "safe_path",
]

log = logging.getLogger(__name__)

PUBLIC_DIR = "public"
_SKIPPED_DIRS = {"node_modules", PUBLIC_DIR}
_MARKDOWN_SUFFIX = ".md"


def files(root: Path) -> dict[str, Path]:
    """``{relative posix path: path}`` of every visible Markdown file, sorted."""
    root = root.resolve()
    found = {path.relative_to(root).as_posix(): path for path in _markdown_files(root)}
    return dict(sorted(found.items()))


def assets(root: Path) -> dict[str, Path]:
    """``{relative posix path: path}`` of every visible non-Markdown file."""
    root = root.resolve()
    found = {
        path.relative_to(root).as_posix(): path
        for path in _visible_files(root)
        if path.suffix != _MARKDOWN_SUFFIX
    }
    return dict(sorted(found.items()))


def docs_file(root: Path, relative: str) -> Path | None:
    """A non-Markdown file under the root, with the ``public/`` fallback."""
    if not relative or is_hidden(relative) or relative.endswith(_MARKDOWN_SUFFIX):
        return None
    for candidate in (relative, f"{PUBLIC_DIR}/{relative}"):
        path = safe_path(root, candidate)
        if path is not None and path.is_file():
            return path
    return None


def read(path: Path) -> str | None:
    """Text of a Markdown file; ``None`` if it was removed meanwhile."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        log.debug("Skipping file removed during scan: %s", path)
        return None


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
    return (path for path in _visible_files(root) if path.suffix == _MARKDOWN_SUFFIX)


def _visible_files(root: Path) -> Iterator[Path]:
    for directory, dirnames, filenames in root.walk(follow_symlinks=False):
        dirnames[:] = sorted(name for name in dirnames if not _skip_dir(name))
        for name in sorted(filenames):
            path = directory / name
            if _is_visible(path, root):
                yield path


def _skip_dir(name: str) -> bool:
    return name.startswith((".", "_")) or name in _SKIPPED_DIRS


def _is_visible(path: Path, root: Path) -> bool:
    if path.name.startswith("."):
        return False
    if path.is_symlink() and not path.resolve().is_relative_to(root):
        log.debug("Skipping symlink outside the docs root: %s", path)
        return False
    return path.is_file()
