import json
from pathlib import Path


class RollbackStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, rollback_id: str, payload: dict) -> Path:
        path = self.root / f"{rollback_id}.json"
        if hasattr(payload, "model_dump"):
            payload = payload.model_dump()
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
