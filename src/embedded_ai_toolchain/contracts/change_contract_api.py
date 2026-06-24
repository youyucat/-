from pathlib import Path

from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.change_contract import AcceptanceTarget


class ChangeContractRequest(BaseModel):
    project_root: Path | None = None
    schema_version: str = "1"
    batch_id: str
    meta: dict[str, object] = Field(default_factory=dict)
    goal: str
    batch_goal: str
    allowed_files: list[str] = Field(default_factory=list)
    change_intent_by_file: dict[str, str] = Field(default_factory=dict)
    acceptance_target: AcceptanceTarget
    constraints: list[str] = Field(default_factory=list)
    risk_level: str
    stop_conditions: list[str] = Field(default_factory=list)
    inputs: dict[str, object] = Field(default_factory=dict)
    outputs: dict[str, object] = Field(default_factory=dict)


class ChangeContractResponse(BaseModel):
    artifact_path: Path | None = None
    schema_version: str = "1"
    batch_id: str
    meta: dict[str, object] = Field(default_factory=dict)
    goal: str
    batch_goal: str
    allowed_files: list[str] = Field(default_factory=list)
    change_intent_by_file: dict[str, str] = Field(default_factory=dict)
    acceptance_target: AcceptanceTarget
    constraints: list[str] = Field(default_factory=list)
    risk_level: str
    stop_conditions: list[str] = Field(default_factory=list)
    inputs: dict[str, object] = Field(default_factory=dict)
    outputs: dict[str, object] = Field(default_factory=dict)
