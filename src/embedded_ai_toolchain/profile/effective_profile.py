from embedded_ai_toolchain.contracts.profiles import (
    CapabilityProfile,
    EffectiveProfile,
    GovernanceProfile,
    ScenarioProfile,
)
from embedded_ai_toolchain.profile.support_matrix import SupportMatrix


class EffectiveProfileBuilder:
    def __init__(self, support_matrix: SupportMatrix | None = None) -> None:
        self.support_matrix = support_matrix or SupportMatrix()

    def build(
        self,
        scenario: str,
        capability_level: str,
        governance_mode: str,
        chip_name: str,
    ) -> dict:
        profile = EffectiveProfile(
            scenario_profile=ScenarioProfile(name=scenario),
            capability_profile=CapabilityProfile(level=capability_level),
            governance_profile=GovernanceProfile(mode=governance_mode),
            chip_name=chip_name,
            scenario_support_level=self.support_matrix.scenario_level(scenario),
            chip_support_level=self.support_matrix.chip_level(chip_name),
            effective_rule_order=[
                "safety",
                "architecture",
                "chip",
                "scenario",
                "capability",
                "governance",
                "project",
            ],
        )
        return profile.model_dump()
