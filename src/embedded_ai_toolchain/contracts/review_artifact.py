from pydantic import BaseModel, Field


class ReviewArtifactRecord(BaseModel):
    schema_version: str = "2"
    batch: dict[str, object] = Field(default_factory=dict)
    contract: dict[str, object] = Field(default_factory=dict)
    generation: dict[str, object] = Field(default_factory=dict)
    inputs: dict[str, object] = Field(default_factory=dict)
    checks: dict[str, object] = Field(default_factory=dict)
    decisions: dict[str, object] = Field(default_factory=dict)
    handoff: dict[str, object] = Field(default_factory=dict)
    outputs: dict[str, object] = Field(default_factory=dict)
    review: dict[str, object] = Field(default_factory=dict)
    governor: dict[str, object] = Field(default_factory=dict)
