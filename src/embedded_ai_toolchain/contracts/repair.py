from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.patch_plan import PatchPlan


class RepairRequest(BaseModel):
    diagnosis_category: str
    diagnosis_summary: str
    diagnosis_source_detail: str
    repair_cycle_count: int
    max_repair_cycles: int
    allowed_scope: list[str]
    auto_repair_allowed: bool = True
    acceptance_contract: dict[str, object] = Field(default_factory=dict)
    evidence_patch_hunks: list[dict[str, object]] = Field(default_factory=list)


class RepairResponse(BaseModel):
    ok: bool
    summary: str
    applied_scope: list[str]
    patch_plan: PatchPlan
    next_action: str
    budget_exhausted: bool
