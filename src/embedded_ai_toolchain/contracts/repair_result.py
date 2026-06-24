from pydantic import BaseModel

from embedded_ai_toolchain.contracts.patch_plan import PatchPlan


class RepairDecisionRecord(BaseModel):
    allowed: bool
    allowed_scope: list[str]
    reason: str
    budget_exhausted: bool


class RepairResultRecord(BaseModel):
    ok: bool
    summary: str
    applied_scope: list[str]
    patch_plan: PatchPlan | None = None
    stop_reason: str | None = None
