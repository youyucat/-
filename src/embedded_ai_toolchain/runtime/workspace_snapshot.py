import json
from pathlib import Path


class WorkspaceSnapshotStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, snapshot_id: str, payload: dict) -> Path:
        path = self.root / f"{snapshot_id}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
