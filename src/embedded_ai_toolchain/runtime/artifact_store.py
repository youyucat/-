import json
from pathlib import Path


class ArtifactStore:
    SUPPORTED_SCHEMA_VERSIONS = {"1.0", "1"}

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, artifact_name: str, payload: dict) -> Path:
        schema_version = payload.get("schema_version")
        if schema_version not in self.SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError("unsupported schema version")
        path = self.root / f"{artifact_name}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
