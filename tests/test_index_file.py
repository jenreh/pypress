import json
import logging
from pathlib import Path

import pytest

from pypress.index_file import INDEX_FILE, InvalidIndexError, load, save, sync
from pypress.models import SiteIndex


def _stored(docs: Path) -> dict:
    return json.loads((docs / INDEX_FILE).read_text(encoding="utf-8"))


def test_sync_writes_index(docs: Path) -> None:
    index = sync(docs)
    assert (docs / INDEX_FILE).is_file()
    assert index.title == "Fixture Docs"
    data = _stored(docs)
    assert data["version"] == 1
    assert [e.get("path", e.get("dir")) for e in data["nav"]] == [
        "index.md",
        "guide",
        "installation.md",
    ]
    assert "explicit_order" not in (docs / INDEX_FILE).read_text()


def test_sync_rerun_is_byte_identical(docs: Path) -> None:
    sync(docs)
    first = (docs / INDEX_FILE).read_bytes()
    mtime = (docs / INDEX_FILE).stat().st_mtime_ns
    sync(docs)
    assert (docs / INDEX_FILE).read_bytes() == first
    assert (docs / INDEX_FILE).stat().st_mtime_ns == mtime
    assert first.endswith(b"}\n")
    assert b'\n  "nav": [\n' in first


def test_sync_keeps_user_edits(docs: Path) -> None:
    sync(docs)
    data = _stored(docs)
    data["title"] = "Edited Site"
    data["nav"][2]["title"] = "Setup"
    data["nav"][2]["order"] = 1
    (docs / INDEX_FILE).write_text(json.dumps(data), encoding="utf-8")

    index = sync(docs)

    assert index.title == "Edited Site"
    assert index.nav[0].title == "Setup"
    assert _stored(docs)["nav"][0]["path"] == "installation.md"


def test_sync_removes_deleted_file(docs: Path) -> None:
    sync(docs)
    (docs / "installation.md").unlink()
    sync(docs)
    assert "installation.md" not in (docs / INDEX_FILE).read_text()


def test_sync_never_indexes_itself(docs: Path) -> None:
    sync(docs)
    sync(docs)
    assert INDEX_FILE not in json.dumps(_stored(docs)["nav"])


def test_sync_leaves_invalid_index_untouched(
    docs: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (docs / INDEX_FILE).write_text("{ not json", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        index = sync(docs)
    assert (docs / INDEX_FILE).read_text() == "{ not json"
    assert index.title == "Fixture Docs"
    assert "leaving it untouched" in caplog.text


def test_load_missing_returns_none(tmp_path: Path) -> None:
    assert load(tmp_path) is None


def test_load_invalid_raises(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILE).write_text('{"nav": 1}', encoding="utf-8")
    with pytest.raises(InvalidIndexError):
        load(tmp_path)


def test_save_is_atomic_and_reports_changes(tmp_path: Path) -> None:
    index = SiteIndex(title="T")
    assert save(tmp_path, index) is True
    assert save(tmp_path, index) is False
    assert sorted(p.name for p in tmp_path.iterdir()) == [INDEX_FILE]
    assert (tmp_path / INDEX_FILE).stat().st_mode & 0o777 == 0o644
    assert load(tmp_path) == index


def test_save_failure_removes_temp_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_replace(self: Path, target: Path) -> Path:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "replace", broken_replace)
    with pytest.raises(OSError, match="disk full"):
        save(tmp_path, SiteIndex(title="T"))
    assert list(tmp_path.iterdir()) == []


def test_load_non_utf8_raises_invalid(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILE).write_bytes(b'{"title": "\xe4"}')
    with pytest.raises(InvalidIndexError):
        load(tmp_path)
