from pathlib import Path

from embedded_ai_toolchain.contracts.baseline import BaselineRecord


class BaselineStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, record: BaselineRecord) -> Path:
        path = self.root / f"{record.baseline_id}.json"
        path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
        return path

    def read(self, baseline_id: str) -> BaselineRecord:
        path = self.root / f"{baseline_id}.json"
        return BaselineRecord.model_validate_json(path.read_text(encoding="utf-8"))
