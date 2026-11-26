import asyncio
import logging
from pathlib import Path

import pytest
from watchfiles import Change

from pypress.watcher import relevant_paths, watch


def test_relevant_paths_filters_and_relativizes(tmp_path: Path) -> None:
    root = tmp_path.resolve()
    changes = {
        (Change.modified, str(root / "guide" / "a.md")),
        (Change.added, str(root / "img" / "logo.PNG")),
        (Change.modified, str(root / "pypress.json")),
        (Change.added, str(root / ".pypress-123.tmp")),
        (Change.modified, str(root / ".pypress" / "index.json")),
        (Change.modified, str(root / "guide" / "pypress.json")),
        (Change.modified, str(root / "node_modules" / "x.md")),
        (Change.modified, str(root / ".config" / "notes.md")),
        (Change.modified, str(root / "theme" / "custom.css")),
        (Change.modified, str(root / "notes.txt")),
        (Change.deleted, str(root / "old.md")),
        (Change.modified, str(tmp_path.parent / "elsewhere.md")),
    }
    assert relevant_paths(tmp_path, changes) == [
        "guide/a.md",
        "img/logo.PNG",
        "old.md",
        "pypress.json",
        "theme/custom.css",
    ]


async def test_watch_reports_markdown_changes(tmp_path: Path) -> None:
    received: list[list[str]] = []
    changed = asyncio.Event()
    stop = asyncio.Event()

    async def on_change(paths: list[str]) -> None:
        received.append(paths)
        changed.set()

    task = asyncio.create_task(watch(tmp_path, on_change, stop_event=stop))
    await asyncio.sleep(0.3)
    (tmp_path / ".pypress").mkdir()
    (tmp_path / ".pypress" / "index.json").write_text("{}", encoding="utf-8")
    (tmp_path / "page.md").write_text("# Page\n", encoding="utf-8")
    await asyncio.wait_for(changed.wait(), timeout=5)
    stop.set()
    await asyncio.wait_for(task, timeout=5)
    assert received[0] == ["page.md"]


async def test_watch_survives_failing_handler(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    calls = asyncio.Event()
    stop = asyncio.Event()

    async def on_change(_paths: list[str]) -> None:
        calls.set()
        raise RuntimeError("boom")

    task = asyncio.create_task(watch(tmp_path, on_change, stop_event=stop))
    await asyncio.sleep(0.3)
    with caplog.at_level(logging.ERROR):
        (tmp_path / "page.md").write_text("# Page\n", encoding="utf-8")
        await asyncio.wait_for(calls.wait(), timeout=5)
        await asyncio.sleep(0.05)
    stop.set()
    await asyncio.wait_for(task, timeout=5)
    assert "Handling file changes failed" in caplog.text
