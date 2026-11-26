from pathlib import Path

import pytest

from pypress.scanner import files, has_markdown, is_hidden, read, safe_path


def _write(root: Path, relative: str, text: str = "# T\n") -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_files_fixture_skips_node_modules(docs: Path) -> None:
    assert list(files(docs)) == [
        "guide/advanced/x.md",
        "guide/index.md",
        "guide/quickstart.md",
        "index.md",
        "installation.md",
    ]


def test_files_ignore_rules(tmp_path: Path) -> None:
    for relative in (
        "keep.md",
        "sub/keep.md",
        ".hidden.md",
        ".config/theme/x.md",
        ".git/x.md",
        "node_modules/a/readme.md",
        "public/x.md",
        "_drafts/x.md",
        "sub/_private/x.md",
        "notes.txt",
        "upper.MD",
    ):
        _write(tmp_path, relative)
    assert list(files(tmp_path)) == ["keep.md", "sub/keep.md"]


def test_read_text_or_none_when_removed(tmp_path: Path) -> None:
    _write(tmp_path, "a.md", "# Ä\n")
    assert files(tmp_path) == {"a.md": tmp_path.resolve() / "a.md"}
    assert read(tmp_path / "a.md") == "# Ä\n"
    assert read(tmp_path / "gone.md") is None


def test_files_skips_symlink_outside_root(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    root = tmp_path / "root"
    _write(outside, "secret.md")
    _write(root, "inside.md")
    (root / "link.md").symlink_to(outside / "secret.md")
    (root / "alias.md").symlink_to(root / "inside.md")
    assert list(files(root)) == ["alias.md", "inside.md"]


def test_has_markdown(tmp_path: Path) -> None:
    assert not has_markdown(tmp_path)
    _write(tmp_path, "node_modules/x.md")
    assert not has_markdown(tmp_path)
    _write(tmp_path, "deep/down/page.md")
    assert has_markdown(tmp_path)


@pytest.mark.parametrize(
    "relative",
    ["../etc/passwd", "a/../../x", "/../x", "a\x00b", "..\\x", "a/..\\..\\b"],
)
def test_safe_path_rejects_escapes(tmp_path: Path, relative: str) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert safe_path(root, relative) is None


def test_safe_path_accepts_inside(tmp_path: Path) -> None:
    assert safe_path(tmp_path, "a/b.png") == tmp_path.resolve() / "a" / "b.png"
    assert safe_path(tmp_path, "/a/../b.png") == tmp_path.resolve() / "b.png"


def test_safe_path_rejects_symlink_out(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "out").symlink_to(tmp_path)
    assert safe_path(root, "out/x") is None


@pytest.mark.parametrize(
    ("relative", "hidden"),
    [
        ("img/logo.png", False),
        ("public/favicon.ico", False),
        (".env", True),
        ("sub/.secret", True),
        (".git/config", True),
        ("_drafts/x.png", True),
        ("node_modules/a/b.js", True),
        ("../etc/passwd", True),
        ("", False),
    ],
)
def test_is_hidden(relative: str, hidden: bool) -> None:
    assert is_hidden(relative) is hidden
