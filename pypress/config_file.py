"""I/O: load the user's site config ``<docs>/pypress.json``."""

import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from pypress import scanner, seo
from pypress.index_file import write_atomic
from pypress.models import SiteIndex
from pypress.nav import default_config, find_page, redirect_target
from pypress.theme import normalize, prune_links

__all__ = [
    "CONFIG_FILE",
    "link_exists",
    "load",
    "load_or_create",
    "migrate_legacy",
    "without_dead_links",
]

log = logging.getLogger(__name__)

CONFIG_FILE = "pypress.json"
# Keys of the old ``theme`` block that belong to the site, not ``themeConfig``.
_SITE_KEYS = ("appearance", "titleTemplate", "markdown", "styles")


def load(root: Path) -> dict[str, Any]:
    """The site config; empty when missing or unreadable.

    A ``pypress.json`` in the old index format is converted once and rewritten.
    """
    path = root / CONFIG_FILE
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        log.warning("Cannot read %s, using defaults: %s", path, error)
        return {}
    if not isinstance(data, dict):
        log.warning("Ignoring %s: expected a JSON object", path)
        return {}
    if _is_legacy(data):
        data = migrate_legacy(data)
        _write(path, data)
        log.info("Converted %s to the site config format", path)
    _check_hostname(path, data)
    return data


def load_or_create(root: Path, index: SiteIndex) -> dict[str, Any]:
    """The site config; a missing file is created from ``index`` first.

    Links to pages that are gone are removed from an existing file.
    """
    path = root / CONFIG_FILE
    if path.exists():
        config = load(root)
        dead: list[str] = []
        live = without_dead_links(root, index, config, dead)
        if dead:
            _write(path, live)
            log.info("Removed dead links from %s: %s", path, ", ".join(dead))
        return live
    config = default_config(index, year=datetime.now(UTC).year)
    _write(path, config)
    log.info("Created %s", path)
    return config


def without_dead_links(
    root: Path,
    index: SiteIndex,
    config: Mapping[str, Any],
    dead: list[str] | None = None,
) -> dict[str, Any]:
    """``config`` without nav and sidebar links to missing pages and files.

    The removed links are appended to ``dead``.
    """
    if not index.all_pages():  # wrong or unreadable folder: keep the user's links
        return dict(config)

    def exists(link: str) -> bool:
        found = link_exists(root, index, link)
        if not found and dead is not None:
            dead.append(link)
        return found

    return prune_links(config, exists)


def link_exists(root: Path, index: SiteIndex, link: str) -> bool:
    """False for a root link (``/x``) that has neither a page nor a docs file."""
    if not link.startswith("/") or link.startswith("//"):
        return True
    path = unquote(urlsplit(link).path)
    if path == "/" or scanner.docs_file(root, path.lstrip("/")):
        return True
    return any(
        find_page(index, url) or redirect_target(index, url)
        for url in (path, normalize(path))
    )


def migrate_legacy(data: Mapping[str, Any]) -> dict[str, Any]:
    """Site config from an old ``{version, title, theme, nav}`` index file."""
    theme = data.get("theme")
    theme = theme if isinstance(theme, dict) else {}
    config: dict[str, Any] = {}
    if isinstance(title := data.get("title"), str):
        config["title"] = title
    config.update({key: theme[key] for key in _SITE_KEYS if key in theme})
    if settings := {k: v for k, v in theme.items() if k not in _SITE_KEYS}:
        config["themeConfig"] = settings
    return config


def _check_hostname(path: Path, config: Mapping[str, Any]) -> None:
    if "sitemap" in config and seo.site_url(config) is None:
        log.warning("Ignoring sitemap.hostname in %s: not an http(s) URL", path)


def _write(path: Path, config: Mapping[str, Any]) -> None:
    write_atomic(path, json.dumps(config, indent=2, ensure_ascii=False) + "\n")


def _is_legacy(data: Mapping[str, Any]) -> bool:
    return "version" in data and isinstance(data.get("nav"), list)
