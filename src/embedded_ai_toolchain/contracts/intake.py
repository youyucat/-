from pathlib import Path

from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.baseline import BaselineCandidate
from embedded_ai_toolchain.contracts.project_intake import Phase0Record
from embedded_ai_toolchain.domain.models import ProjectProfile, TargetManifest, UnknownItem


class IntakeRequest(BaseModel):
    project_name: str
    project_root: Path
    scenario: str = "baremetal"
    chip_name: str
    package: str
    flash_kb: int
    ram_kb: int
    debug_interface: str
    clock_source: str
    pin_map: dict[str, str]
    toolchain_name: str
    verification_mode: str
    governance_mode: str
    auto_repair_scope: list[str]
    unknowns: list[UnknownItem]
    baseline_path: Path | None
    conflict_keys: list[str] = Field(default_factory=list)


class IntakeResponse(BaseModel):
    can_proceed: bool
    cold_start: bool
    phase0_session_id: str | None = None
    blocking_unknown_keys: list[str]
    next_action: str
    unknowns: list[UnknownItem]
    normalized_project_profile: ProjectProfile
    normalized_target_manifest: TargetManifest
    phase0: Phase0Record
    baseline_candidate: BaselineCandidate
