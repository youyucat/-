from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.patch_plan import PatchPlan
from embedded_ai_toolchain.contracts.rollback import RollbackRecord


class TimelineMeta(BaseModel):
    started_at: str
    finished_at: str


class EvidenceRecord(BaseModel):
    raw_paths: list[str] = Field(default_factory=list)
    summaries: list[str] = Field(default_factory=list)


class RepairAttemptRecord(BaseModel):
    cycle: int
    summary: str
    rolled_back: bool
    patch_plan: PatchPlan | None = None
    stop_reason: str | None = None
    rollback: RollbackRecord | None = None
