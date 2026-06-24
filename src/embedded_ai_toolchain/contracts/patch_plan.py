from pydantic import BaseModel, Field


class PatchPlan(BaseModel):
    allowed_scope: list[str]
    intended_change: str
    risk_level: str
    acceptance_contract: dict[str, object] = Field(default_factory=dict)
    evidence_bindings: list[dict[str, object]] = Field(default_factory=list)
