from pathlib import Path

from pydantic import BaseModel, Field


class FeatureAcceptanceRequest(BaseModel):
    project_root: Path
    passed: bool
    updated_by: str | None = None
    summary: str
    observations: list[str] = Field(default_factory=list)
    report_path: Path | None = None


class FeatureAcceptanceRecord(BaseModel):
    schema_version: str = "1"
    recorded: bool = True
    reason: str | None = None
    passed: bool
    acceptance_mode: str | None = None
    feature_goal: str | None = None
    feature_type: str | None = None
    updated_by: str | None = None
    summary: str
    observations: list[str] = Field(default_factory=list)
    linked_report_path: str | None = None
    confirmed_facts: dict[str, object] = Field(default_factory=dict)
    closure_status: dict[str, object] = Field(default_factory=dict)
    artifact_path: str | None = None
    history_path: str | None = None
