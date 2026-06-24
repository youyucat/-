from pydantic import BaseModel, Field


class ReviewRecord(BaseModel):
    attempted: bool
    passed: bool
    risk_level: str
    must_fix: list[str] = Field(default_factory=list)
    rule_hits: list[str] = Field(default_factory=list)
    artifact_path: str | None = None
