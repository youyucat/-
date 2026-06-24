from pydantic import BaseModel, Field


class RollbackRecord(BaseModel):
    rollback_id: str | None = None
    snapshot_id: str
    triggered_by: str
    applied: bool
    path: str | None = None
    evidence_bindings: list[dict[str, object]] = Field(default_factory=list)
