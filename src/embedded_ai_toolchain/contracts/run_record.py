from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.evidence import EvidenceRecord, RepairAttemptRecord, TimelineMeta
from embedded_ai_toolchain.contracts.runtime_agents import RuntimeAgentRecord


class RunRecord(BaseModel):
    schema_version: str
    run_id: str
    final_state: str
    cold_start: bool = False
    requires_approval: bool = False
    timeline: list[dict[str, object]] = Field(default_factory=list)
    baseline: dict[str, object] = Field(default_factory=dict)
    diagnosis: dict[str, object] = Field(default_factory=dict)
    repair: dict[str, object] = Field(default_factory=dict)
    repair_policy: dict[str, object] = Field(default_factory=dict)
    lock: dict[str, object] = Field(default_factory=dict)
    toolchain_manifest: dict[str, object] | None = None
    oracle_definition: dict[str, object] | None = None
    oracle_governance: dict[str, object] | None = None
    ai_execution_manifest: dict[str, object] | None = None
    change_contract: dict[str, object] | None = None
    generated_change_record: dict[str, object] | None = None
    execution_plan: dict[str, object] | None = None
    execution_trace: list[dict[str, object]] = Field(default_factory=list)
    stage_execution: dict[str, str] | None = None
    generation: dict[str, object] = Field(default_factory=dict)
    review: dict[str, object] = Field(default_factory=dict)
    governor: dict[str, object] = Field(default_factory=dict)
    build_error: dict[str, object] | None = None
    flash_error: dict[str, object] | None = None
    verify_error: dict[str, object] | None = None
    timeline_meta: TimelineMeta
    evidence: EvidenceRecord
    repair_attempts: list[RepairAttemptRecord] = Field(default_factory=list)
    workspace_snapshot: dict[str, object] | None = None
    runtime_agents: list[RuntimeAgentRecord] = Field(default_factory=list)
    supervision_chain: list[str] = Field(default_factory=list)
    hardware_acceptance: dict[str, object] | None = None
    closure_status: dict[str, object] | None = None
    recovery: dict[str, object] = Field(default_factory=dict)
