import json
import socket
import tomllib
from pathlib import Path
from typing import Any

import pytest
import typer
import uvicorn
from typer.testing import CliRunner

from pypress import cli
from pypress.cli import app, find_free_port
from pypress.config_file import CONFIG_FILE
from pypress.index_file import INDEX_FILE

runner = CliRunner()


def test_version_is_the_released_one() -> None:
    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    released = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == f"pypress {released['version']}"


def test_index_only_writes_index(docs: Path) -> None:
    result = runner.invoke(app, [str(docs), "--index-only"])
    assert result.exit_code == 0, result.output
    data = json.loads((docs / INDEX_FILE).read_text(encoding="utf-8"))
    assert data["title"] == "Fixture Docs"
    config = json.loads((docs / CONFIG_FILE).read_text(encoding="utf-8"))
    assert config["title"] == "Fixture Docs"
    assert set(config["themeConfig"]) == {"nav", "sidebar", "footer"}


def test_index_only_is_stable(docs: Path) -> None:
    runner.invoke(app, [str(docs), "--index-only"])
    first = (docs / INDEX_FILE).read_bytes()
    runner.invoke(app, [str(docs), "--index-only"])
    assert (docs / INDEX_FILE).read_bytes() == first


def test_index_only_converts_old_config(docs: Path) -> None:
    old = {"version": 1, "title": "Old", "theme": {"logo": "/l.svg"}, "nav": []}
    (docs / CONFIG_FILE).write_text(json.dumps(old), encoding="utf-8")
    runner.invoke(app, [str(docs), "--index-only"])
    config = json.loads((docs / CONFIG_FILE).read_text(encoding="utf-8"))
    assert config == {"title": "Old", "themeConfig": {"logo": "/l.svg"}}


def test_build_writes_site_without_serving(
    docs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "_serve", _fail_serve)
    out = tmp_path / "site"
    result = runner.invoke(app, [str(docs), "--build", str(out)])
    assert result.exit_code == 0, result.output
    assert (out / "guide" / "quickstart.html").is_file()
    assert (docs / CONFIG_FILE).is_file()


def test_build_with_llms_txt(docs: Path, tmp_path: Path) -> None:
    out = tmp_path / "site"
    result = runner.invoke(app, [str(docs), "--build", str(out), "--llms-txt"])
    assert result.exit_code == 0, result.output
    assert (out / "llms.txt").is_file()


def test_llms_txt_without_build_fails(docs: Path) -> None:
    result = runner.invoke(app, [str(docs), "--llms-txt", "--index-only"])
    assert result.exit_code != 0
    assert "--build" in result.output


def test_build_with_index_only_fails(docs: Path, tmp_path: Path) -> None:
    out = tmp_path / "site"
    result = runner.invoke(app, [str(docs), "--build", str(out), "--index-only"])
    assert result.exit_code != 0
    assert not out.exists()


def test_build_refusal_exits_2(docs: Path, tmp_path: Path) -> None:
    out = tmp_path / "site"
    out.mkdir()
    (out / "keep.txt").write_text("mine", encoding="utf-8")
    result = runner.invoke(app, [str(docs), "--build", str(out)])
    assert result.exit_code == 2
    assert "not empty" in result.output


def _fail_serve(*args: Any, **kwargs: Any) -> None:
    raise AssertionError("build must not serve")


def test_missing_dir_fails(tmp_path: Path) -> None:
    result = runner.invoke(app, [str(tmp_path / "nope"), "--index-only"])
    assert result.exit_code == 2


def test_dir_without_markdown_fails(tmp_path: Path) -> None:
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "x.md").write_text("# x", encoding="utf-8")
    result = runner.invoke(app, [str(tmp_path), "--index-only"])
    assert result.exit_code == 1
    assert not (tmp_path / INDEX_FILE).exists()


def test_missing_index_md_only_warns(tmp_path: Path) -> None:
    (tmp_path / "page.md").write_text("# Page\n", encoding="utf-8")
    result = runner.invoke(app, [str(tmp_path), "--index-only"])
    assert result.exit_code == 0
    assert "No index.md" in result.output


def test_invalid_log_level(docs: Path) -> None:
    result = runner.invoke(app, [str(docs), "--index-only", "--log-level", "loud"])
    assert result.exit_code != 0


def test_serve_starts_uvicorn(docs: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    servers: list[Any] = []

    def fake_run(self: Any, sockets: Any = None) -> None:
        servers.append(self)

    monkeypatch.setattr(cli._Server, "run", fake_run)
    port = find_free_port("127.0.0.1", 18765)

    result = runner.invoke(
        app, [str(docs), "--port", str(port), "--no-watch", "--log-level", "DEBUG"]
    )

    assert result.exit_code == 0, result.output
    config = servers[0].config
    assert config.log_level == "debug"
    assert config.access_log is True
    assert config.host == "127.0.0.1"
    assert config.port == port
    assert servers[0]._open_url == f"http://127.0.0.1:{port}/"


@pytest.mark.parametrize(("started", "expected"), [(True, ["http://x/"]), (False, [])])
async def test_browser_opens_only_after_bind(
    monkeypatch: pytest.MonkeyPatch, started: bool, expected: list[str]
) -> None:
    opened: list[str] = []

    async def fake_startup(self: Any, sockets: Any = None) -> None:
        self.started = started

    monkeypatch.setattr(uvicorn.Server, "startup", fake_startup)
    monkeypatch.setattr(cli.webbrowser, "open", opened.append)
    server = cli._Server(uvicorn.Config(app="pypress.server:create_app"), "http://x/")
    await server.startup()
    assert opened == expected


async def test_no_browser_with_no_open(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []

    async def fake_startup(self: Any, sockets: Any = None) -> None:
        self.started = True

    monkeypatch.setattr(uvicorn.Server, "startup", fake_startup)
    monkeypatch.setattr(cli.webbrowser, "open", opened.append)
    await cli._Server(uvicorn.Config(app="pypress.server:create_app"), None).startup()
    assert opened == []


def test_find_free_port_skips_busy_port() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        taken = busy.getsockname()[1]
        assert find_free_port("127.0.0.1", taken) != taken


def test_find_free_port_gives_up() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        taken = busy.getsockname()[1]
        with pytest.raises(typer.BadParameter):
            find_free_port("127.0.0.1", taken, attempts=1)
