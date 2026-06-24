from pydantic import BaseModel, Field


class DiagnosisResultRecord(BaseModel):
    ok: bool
    summary: str
    category: str
    source_detail: str
    pipeline_stage: str
    technical_category: str
    auto_repair_allowed: bool
    requires_user_intervention: bool = False
    intervention_type: str | None = None
    acceptance_contract: dict[str, object] = Field(default_factory=dict)
    evidence_patch_hunks: list[dict[str, object]] = Field(default_factory=list)
