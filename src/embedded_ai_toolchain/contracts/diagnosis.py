from pydantic import BaseModel


class DiagnosisRequest(BaseModel):
    timeline: list[dict[str, str | bool]]
    verify_detail: str


class DiagnosisResponse(BaseModel):
    ok: bool
    summary: str
    category: str
    source_detail: str
    next_action: str
    pipeline_stage: str
    technical_category: str
    auto_repair_allowed: bool
    requires_user_intervention: bool = False
    intervention_type: str | None = None
