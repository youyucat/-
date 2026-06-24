import json
from pathlib import Path

from embedded_ai_toolchain.contracts.phase0_session import Phase0SessionRecord


class Phase0SessionStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def read(self, session_id: str) -> Phase0SessionRecord | None:
        path = self.root / f"{session_id}.json"
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Phase0SessionRecord(**payload)

    def write(self, record: Phase0SessionRecord) -> Path:
        path = self.root / f"{record.session_id}.json"
        path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
        return path
