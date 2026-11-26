import shutil
from pathlib import Path

import pytest

FIXTURE_DOCS = Path(__file__).parent / "fixtures" / "docs"


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    """A writable copy of tests/fixtures/docs (without a stored pypress.json)."""
    target = tmp_path / "docs"
    shutil.copytree(FIXTURE_DOCS, target, ignore=shutil.ignore_patterns("pypress.json"))
    return target
