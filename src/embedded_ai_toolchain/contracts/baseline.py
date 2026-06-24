from pathlib import Path

from pydantic import BaseModel


class BaselineCandidate(BaseModel):
    status: str
    baseline_id: str | None = None
    baseline_path: Path | None = None
    requires_establishment: bool


class BaselineRecord(BaseModel):
    schema_version: str
    baseline_id: str
    project_name: str
    oracle_version: str
    toolchain_fingerprint: str
    ai_fingerprint: str
    established_from_cold_start: bool
