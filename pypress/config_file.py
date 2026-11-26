"""I/O: load the user's site config ``<docs>/pypress.json``."""

import json
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from pypress.index_file import write_atomic

__all__ = ["CONFIG_FILE", "load", "migrate_legacy"]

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
        write_atomic(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        log.info("Converted %s to the site config format", path)
    return data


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


def _is_legacy(data: Mapping[str, Any]) -> bool:
    return "version" in data and isinstance(data.get("nav"), list)
