"""I/O: load, save and sync the page index ``<docs>/.pypress/index.json``."""

import logging
import tempfile
from pathlib import Path

from pydantic import ValidationError

from pypress import scanner
from pypress.index import assemble, cached_pages, default_site_name
from pypress.markdown import ParsedPage, parse_page
from pypress.models import SiteIndex

__all__ = ["INDEX_FILE", "InvalidIndexError", "load", "save", "sync", "write_atomic"]

log = logging.getLogger(__name__)

INDEX_FILE = ".pypress/index.json"
_FILE_MODE = 0o644


class InvalidIndexError(ValueError):
    """The index file exists but cannot be parsed."""


def load(root: Path) -> SiteIndex | None:
    """Stored index, ``None`` if there is none yet."""
    path = root / INDEX_FILE
    if not path.is_file():
        return None
    try:
        return SiteIndex.from_json(path.read_text(encoding="utf-8"))
    except (ValidationError, UnicodeDecodeError) as error:
        raise InvalidIndexError(str(error)) from error


def save(root: Path, index: SiteIndex) -> bool:
    """Atomically write the index; returns False when the file is unchanged."""
    path = root / INDEX_FILE
    path.parent.mkdir(exist_ok=True)
    return write_atomic(path, index.to_json())


def write_atomic(path: Path, text: str) -> bool:
    """Write ``text`` via a temp file and rename; False when already equal."""
    content = text.encode("utf-8")
    if path.is_file() and path.read_bytes() == content:
        return False
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".pypress-", suffix=".tmp", delete=False
    ) as handle:
        written = Path(handle.name)
        try:
            handle.write(content)
            handle.close()
            written.chmod(_FILE_MODE)
            written.replace(path)
        except OSError:
            written.unlink(missing_ok=True)
            raise
    log.debug("Wrote %s", path)
    return True


def sync(root: Path) -> SiteIndex:
    """Scan, parse changed pages only, save and return the index."""
    root = root.resolve()
    try:
        stored = load(root)
    except InvalidIndexError as error:
        log.warning("Rebuilding unreadable %s: %s", INDEX_FILE, error)
        stored = None
    found = scanner.files(root)
    stamps = {relative: _stamp(path) for relative, path in found.items()}
    cached = cached_pages(stored, stamps)
    parsed: dict[str, ParsedPage] = {}
    for relative, path in found.items():
        if relative in cached:
            parsed[relative] = cached[relative]
        elif (text := scanner.read(path)) is not None:
            parsed[relative] = parse_page(text)
    log.debug("Parsed %d of %d pages", len(parsed) - len(cached), len(parsed))
    index = assemble(parsed, default_site_name(root), stamps)
    if save(root, index):
        log.debug("Updated %s", root / INDEX_FILE)
    return index


def _stamp(path: Path) -> str:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return ""
    return f"{stat.st_mtime_ns}:{stat.st_size}"
