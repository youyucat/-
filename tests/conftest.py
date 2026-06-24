from pathlib import Path

import pytest


@pytest.fixture
def runtime_root(tmp_path: Path) -> Path:
    return tmp_path / ".runtime"