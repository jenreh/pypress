import shutil
from pathlib import Path

import pytest

FIXTURE_DOCS = Path(__file__).parent / "fixtures" / "docs"


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    """A writable copy of tests/fixtures/docs (without config or page index)."""
    target = tmp_path / "docs"
    ignore = shutil.ignore_patterns("pypress.json", ".pypress")
    shutil.copytree(FIXTURE_DOCS, target, ignore=ignore)
    return target
