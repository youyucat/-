from pydantic import BaseModel, Field


class GovernorRecord(BaseModel):
    attempted: bool
    passed: bool
    self_approval_detected: bool
    evidence_hidden: bool
    out_of_order_transition: bool
    violations: list[str] = Field(default_factory=list)
    blocking_reason: str | None = None
