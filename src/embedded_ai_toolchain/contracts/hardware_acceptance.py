from pydantic import BaseModel, Field


class ReleaseGateResult(BaseModel):
    release_ready: bool
    reasons: list[str] = Field(default_factory=list)


class HardwareAcceptanceRecord(BaseModel):
    schema_version: str = "1"
    hardware_results: dict[str, bool] = Field(default_factory=dict)
    updated_by: str | None = None
    notes: list[str] = Field(default_factory=list)
    evidence_sources: list[dict[str, object]] = Field(default_factory=list)
    release_gate: ReleaseGateResult
