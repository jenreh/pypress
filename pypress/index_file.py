"""I/O: load, save and sync ``<docs>/pypress.json``."""

import logging
import tempfile
from pathlib import Path

from pydantic import ValidationError

from pypress import scanner
from pypress.index import build, default_site_name, merge
from pypress.models import SiteIndex

__all__ = ["INDEX_FILE", "InvalidIndexError", "load", "save", "sync"]

log = logging.getLogger(__name__)

INDEX_FILE = "pypress.json"
_FILE_MODE = 0o644


class InvalidIndexError(ValueError):
    """``pypress.json`` exists but cannot be parsed."""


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
    content = index.to_json().encode("utf-8")
    if path.is_file() and path.read_bytes() == content:
        return False
    with tempfile.NamedTemporaryFile(
        dir=root, prefix=".pypress-", suffix=".tmp", delete=False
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
    """Scan, build, merge with the stored index and save. Returns the result."""
    root = root.resolve()
    fresh = build(scanner.scan(root), default_site_name(root))
    try:
        stored = load(root)
    except InvalidIndexError as error:
        log.warning("Cannot read %s, leaving it untouched: %s", INDEX_FILE, error)
        return fresh
    merged = merge(fresh, stored)
    if save(root, merged):
        log.debug("Updated %s", root / INDEX_FILE)
    return merged
