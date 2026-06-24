from pathlib import Path

import pytest

from embedded_ai_toolchain.runtime.artifact_store import ArtifactStore


def test_artifact_store_rejects_unknown_schema_version(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path)

    with pytest.raises(ValueError, match="unsupported schema version"):
        store.write("project-profile", {"schema_version": "9.9", "project_name": "demo"})
