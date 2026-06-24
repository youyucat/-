from pathlib import Path

from pydantic import BaseModel, Field

from embedded_ai_toolchain.domain.enums import GovernanceMode, Scenario, UnknownSeverity


class UnknownItem(BaseModel):
    schema_version: str
    key: str
    severity: UnknownSeverity
    question: str


class ProjectProfile(BaseModel):
    schema_version: str
    project_name: str
    project_root: Path
    scenario: Scenario
    governance_mode: GovernanceMode
    toolchain_name: str
    verification_mode: str
    auto_repair_scope: list[str]


class TargetManifest(BaseModel):
    schema_version: str
    chip_name: str
    package: str
    flash_kb: int = Field(gt=0)
    ram_kb: int = Field(gt=0)
    debug_interface: str
    clock_source: str
    pin_map: dict[str, str]


class ToolchainManifest(BaseModel):
    schema_version: str
    toolchain_name: str
    gcc_version: str
    openocd_version: str
    build_system: str


class AIExecutionManifest(BaseModel):
    schema_version: str
    model_name: str
    provider: str
    prompt_version: str
    reviewer_enabled: bool


class OracleDefinition(BaseModel):
    schema_version: str
    oracle_version: str
    validation_script: str
    success_criteria: list[str]
    updated_by: str
    update_reason: str
