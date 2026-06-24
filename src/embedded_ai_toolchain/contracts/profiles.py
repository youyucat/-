from pydantic import BaseModel


class ScenarioProfile(BaseModel):
    name: str


class CapabilityProfile(BaseModel):
    level: str


class GovernanceProfile(BaseModel):
    mode: str


class EffectiveProfile(BaseModel):
    scenario_profile: ScenarioProfile
    capability_profile: CapabilityProfile
    governance_profile: GovernanceProfile
    chip_name: str
    scenario_support_level: str
    chip_support_level: str
    effective_rule_order: list[str]
