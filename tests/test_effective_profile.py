from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_effective_profile_builder_composes_scenario_capability_and_governance() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="STM32F407VG",
    )

    assert profile["scenario_profile"]["name"] == "freertos"
    assert profile["capability_profile"]["level"] == "C2"
    assert profile["governance_profile"]["mode"] == "checkpoint"
    assert profile["effective_rule_order"] == [
        "safety",
        "architecture",
        "chip",
        "scenario",
        "capability",
        "governance",
        "project",
    ]
