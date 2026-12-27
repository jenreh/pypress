import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pypress.config_file import (
    CONFIG_FILE,
    link_exists,
    load,
    load_or_create,
    migrate_legacy,
)
from pypress.index import build
from pypress.models import SiteIndex
from pypress.nav import default_config


def _write(root: Path, data: object) -> None:
    (root / CONFIG_FILE).write_text(json.dumps(data), encoding="utf-8")


def test_missing_config_is_empty(tmp_path: Path) -> None:
    assert load(tmp_path) == {}


def test_config_is_returned_as_written(tmp_path: Path) -> None:
    config = {
        "title": "Docs",
        "themeConfig": {"nav": [{"text": "Guide", "link": "/guide/"}]},
    }
    _write(tmp_path, config)
    assert load(tmp_path) == config


@pytest.mark.parametrize(
    ("raw", "message"),
    [("{ not json", "Cannot read"), ("[1, 2]", "expected a JSON object")],
)
def test_unreadable_config_falls_back(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, raw: str, message: str
) -> None:
    (tmp_path / CONFIG_FILE).write_text(raw, encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        assert load(tmp_path) == {}
    assert message in caplog.text
    assert (tmp_path / CONFIG_FILE).read_text(encoding="utf-8") == raw


def test_migrate_legacy_splits_theme_block() -> None:
    legacy = {
        "version": 1,
        "title": "Site",
        "theme": {
            "logo": "/logo.svg",
            "appearance": "dark",
            "titleTemplate": ":title - Docs",
            "markdown": {"lineNumbers": False},
            "styles": ["custom.css"],
        },
        "nav": [{"type": "page", "path": "a.md", "title": "A"}],
    }
    assert migrate_legacy(legacy) == {
        "title": "Site",
        "appearance": "dark",
        "titleTemplate": ":title - Docs",
        "markdown": {"lineNumbers": False},
        "styles": ["custom.css"],
        "themeConfig": {"logo": "/logo.svg"},
    }
    assert migrate_legacy({"version": 1, "title": 3, "theme": [], "nav": []}) == {}


def test_legacy_file_is_rewritten_once(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _write(tmp_path, {"version": 1, "title": "Site", "nav": []})
    with caplog.at_level(logging.INFO):
        assert load(tmp_path) == {"title": "Site"}
    assert "Converted" in caplog.text
    text = (tmp_path / CONFIG_FILE).read_text(encoding="utf-8")
    assert text == '{\n  "title": "Site"\n}\n'
    caplog.clear()
    assert load(tmp_path) == {"title": "Site"}
    assert "Converted" not in caplog.text


def _index() -> SiteIndex:
    return build({"index.md": "# Home\n", "guide/start.md": "# Start\n"}, "site")


def test_load_or_create_writes_default_when_missing(tmp_path: Path) -> None:
    config = load_or_create(tmp_path, _index())
    assert config == default_config(_index(), year=datetime.now(UTC).year)
    assert json.loads((tmp_path / CONFIG_FILE).read_text(encoding="utf-8")) == config
    assert (tmp_path / CONFIG_FILE).read_text(encoding="utf-8").endswith("}\n")


def test_load_or_create_keeps_existing_config(tmp_path: Path) -> None:
    _write(tmp_path, {"title": "Mine"})
    assert load_or_create(tmp_path, _index()) == {"title": "Mine"}
    assert json.loads((tmp_path / CONFIG_FILE).read_text()) == {"title": "Mine"}


def test_load_or_create_removes_links_to_deleted_pages(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    load_or_create(tmp_path, _index())
    remaining = build({"index.md": "# Home\n"}, "site")
    with caplog.at_level(logging.INFO):
        config = load_or_create(tmp_path, remaining)
    assert config["themeConfig"] == {
        "nav": [],
        "sidebar": {"/": [{"text": "Home", "link": "/"}]},
        "footer": {
            "message": "Home",
            "copyright": f"Copyright © {datetime.now(UTC).year}",
        },
    }
    assert json.loads((tmp_path / CONFIG_FILE).read_text()) == config
    assert "/guide/start" in caplog.text


def test_load_or_create_keeps_formatting_without_dead_links(tmp_path: Path) -> None:
    raw = '{"themeConfig": {"nav": [{"text": "S", "link": "/guide/start"}]}}'
    (tmp_path / CONFIG_FILE).write_text(raw, encoding="utf-8")
    load_or_create(tmp_path, _index())
    assert (tmp_path / CONFIG_FILE).read_text(encoding="utf-8") == raw


def test_load_or_create_keeps_links_when_no_page_is_found(tmp_path: Path) -> None:
    config = load_or_create(tmp_path, _index())
    assert load_or_create(tmp_path, SiteIndex(title="site")) == config


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        ("/", True),
        ("/guide/start", True),
        ("/guide/start.md#x", True),
        ("/guide/start.html?q=1", True),
        ("/guide/st%61rt", True),
        ("/index", True),
        ("/files/a.pdf", True),
        ("https://example.com/gone", True),
        ("//example.com/gone", True),
        ("#gone", True),
        ("relative", True),
        ("/guide/gone", False),
        ("/guide/gone.md", False),
        ("/files/gone.pdf", False),
    ],
)
def test_link_exists(tmp_path: Path, link: str, expected: bool) -> None:
    (tmp_path / "public" / "files").mkdir(parents=True)
    (tmp_path / "public" / "files" / "a.pdf").write_text("x")
    assert link_exists(tmp_path, _index(), link) is expected
