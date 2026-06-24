from pathlib import Path

from pydantic import BaseModel


class PhaseGateRecord(BaseModel):
    complete: bool
    detail: str | None = None


class BaselineGateRecord(BaseModel):
    complete: bool
    cold_start: bool
    requires_establishment: bool = False
    baseline_path: Path | None = None
    detail: str | None = None


class Phase0Record(BaseModel):
    project_intake: PhaseGateRecord
    target_confirmation: PhaseGateRecord
    constraint_confirmation: PhaseGateRecord
    baseline_confirmation: BaselineGateRecord
