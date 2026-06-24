from pathlib import Path

from pydantic import BaseModel, Field

from embedded_ai_toolchain.domain.models import UnknownItem


class InputBinding(BaseModel):
    mode: str
    pins: list[str] = Field(default_factory=list)
    active_level: str


class FeatureIntakeRequest(BaseModel):
    project_root: Path
    feature_goal: str
    feature_type: str
    acceptance_mode: str | None = None
    display_controller: str | None = None
    display_bus: str | None = None
    display_resolution: str | None = None
    display_pins: dict[str, str] = Field(default_factory=dict)
    input_bindings: dict[str, InputBinding] = Field(default_factory=dict)
    input_keys: dict[str, str] = Field(default_factory=dict)
    serial_port: str | None = None
    serial_request: str | None = None
    serial_expect: str | None = None


class FeatureIntakeResponse(BaseModel):
    can_proceed: bool
    blocking_unknown_keys: list[str]
    next_action: str
    unknowns: list[UnknownItem]
    confirmed_facts: dict[str, object] = Field(default_factory=dict)
