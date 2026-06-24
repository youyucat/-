import json
from pathlib import Path

from embedded_ai_toolchain.contracts.evidence import EvidenceRecord, TimelineMeta
from embedded_ai_toolchain.contracts.run_record import RunRecord


class RunRecordWriter:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.last_path: Path | None = None

    def _json_safe(self, value: object) -> object:
        if hasattr(value, "model_dump"):
            return self._json_safe(value.model_dump())
        if isinstance(value, dict):
            return {key: self._json_safe(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._json_safe(item) for item in value]
        return value

    def write(self, run_id: str, payload: dict) -> Path:
        merged_payload = {
            "schema_version": "1",
            "run_id": run_id,
            "timeline_meta": TimelineMeta(started_at="", finished_at=""),
            "evidence": EvidenceRecord(raw_paths=[], summaries=[]),
            "repair_attempts": [],
            "runtime_agents": [],
            "supervision_chain": [],
            "recovery": {},
            **payload,
        }
        record = RunRecord(**merged_payload)
        return self.write_model(record)

    def write_model(self, record: RunRecord) -> Path:
        path = self.root / f"{record.run_id}.json"
        payload = self._json_safe(record)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self.last_path = path
        return path
