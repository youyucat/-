from pydantic import BaseModel, Field


class LayeredPolicyDecision(BaseModel):
    action: str
    allowed: bool
    requires_approval: bool
    winning_layer: str
    reason: str
    evaluated_layers: list[str] = Field(default_factory=list)

    def __getitem__(self, key: str) -> object:
        return getattr(self, key)
