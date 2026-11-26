import json
import logging
from pathlib import Path

import pytest

from pypress import index_file
from pypress.index_file import INDEX_FILE, InvalidIndexError, load, save, sync
from pypress.markdown import ParsedPage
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
    assert data["nav"][0]["stamp"]


def test_sync_rerun_is_byte_identical(docs: Path) -> None:
    sync(docs)
    first = (docs / INDEX_FILE).read_bytes()
    mtime = (docs / INDEX_FILE).stat().st_mtime_ns
    sync(docs)
    assert (docs / INDEX_FILE).read_bytes() == first
    assert (docs / INDEX_FILE).stat().st_mtime_ns == mtime
    assert first.endswith(b"}\n")
    assert b'\n  "nav": [\n' in first


def test_sync_parses_only_changed_pages(
    docs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sync(docs)
    parsed: list[str] = []
    real = index_file.parse_page

    def spy(text: str) -> ParsedPage:
        parsed.append(text.splitlines()[0])
        return real(text)

    monkeypatch.setattr(index_file, "parse_page", spy)
    (docs / "installation.md").write_text("# Setup\n## Steps\n", encoding="utf-8")

    index = sync(docs)

    assert len(parsed) == 2  # the changed page and the root index.md
    assert "# Setup" in parsed
    page = next(p for p in index.all_pages() if p.path == "installation.md")
    assert page.title == "Setup"
    assert [h.text for h in page.headings] == ["Steps"]


def test_sync_never_writes_the_config(docs: Path) -> None:
    sync(docs)
    assert not (docs / "pypress.json").exists()


def test_sync_removes_deleted_file(docs: Path) -> None:
    sync(docs)
    (docs / "installation.md").unlink()
    sync(docs)
    assert "installation.md" not in (docs / INDEX_FILE).read_text()


def test_sync_never_indexes_itself(docs: Path) -> None:
    sync(docs)
    sync(docs)
    assert INDEX_FILE not in json.dumps(_stored(docs)["nav"])


def test_sync_rebuilds_invalid_index(
    docs: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (docs / INDEX_FILE).parent.mkdir()
    (docs / INDEX_FILE).write_text("{ not json", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        index = sync(docs)
    assert index.title == "Fixture Docs"
    assert _stored(docs)["title"] == "Fixture Docs"
    assert "Rebuilding unreadable" in caplog.text


def test_load_missing_returns_none(tmp_path: Path) -> None:
    assert load(tmp_path) is None


def test_load_invalid_raises(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILE).parent.mkdir()
    (tmp_path / INDEX_FILE).write_text('{"nav": 1}', encoding="utf-8")
    with pytest.raises(InvalidIndexError):
        load(tmp_path)


def test_save_is_atomic_and_reports_changes(tmp_path: Path) -> None:
    index = SiteIndex(title="T")
    assert save(tmp_path, index) is True
    assert save(tmp_path, index) is False
    assert [p.name for p in (tmp_path / INDEX_FILE).parent.iterdir()] == ["index.json"]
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
    assert list((tmp_path / INDEX_FILE).parent.iterdir()) == []


def test_load_non_utf8_raises_invalid(tmp_path: Path) -> None:
    (tmp_path / INDEX_FILE).parent.mkdir()
    (tmp_path / INDEX_FILE).write_bytes(b'{"title": "\xe4"}')
    with pytest.raises(InvalidIndexError):
        load(tmp_path)
