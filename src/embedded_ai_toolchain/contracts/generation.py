from pydantic import BaseModel, Field


class GenerationRecord(BaseModel):
    attempted: bool
    change_intent: str
    assumptions: list[str] = Field(default_factory=list)
    impact_scope: list[str] = Field(default_factory=list)
    dangerous_actions: list[str] = Field(default_factory=list)
    manual_approval_granted: bool = False
    requires_review: bool = True
    requires_governor_clearance: bool = True
    feature_goal: str | None = None
    batch_goal: str | None = None
    allowed_files: list[str] = Field(default_factory=list)
    acceptance_target: dict[str, object] | None = None
    architecture_profile: dict[str, object] = Field(default_factory=dict)
    coding_rules: list[str] = Field(default_factory=list)
    generation_packet: dict[str, object] = Field(default_factory=dict)
    review_packet: dict[str, object] = Field(default_factory=dict)
    forbidden_targets: list[str] = Field(default_factory=list)
    required_workflow_artifacts: list[str] = Field(default_factory=list)
