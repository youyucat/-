from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.contracts.verification import VerificationContract


class VariantExecutionRequest(BaseModel):
    variant_root: Path
    records_dir: Path
    locks_dir: Path
    target_id: str
    governance_mode: str = "full_auto"
    execution_mode: str = "dry_run"
    approval_granted: bool = False
    requested_real_stages: list[str] = Field(default_factory=list)
    stage_approvals: dict[str, bool] = Field(default_factory=dict)
    runner_backend: str = "recording"
    cold_start: bool = False
    runtime_inputs: dict[str, Any] = Field(default_factory=dict)
    verification_contract: VerificationContract | None = None


class VariantExecutionPlanResponse(BaseModel):
    can_execute: bool
    backend_hint: str | None = None
    missing_inputs: list[str] = Field(default_factory=list)
    missing_tools: list[str] = Field(default_factory=list)
    loop_request: LoopRequest | None = None
    verification_contract: VerificationContract | None = None
