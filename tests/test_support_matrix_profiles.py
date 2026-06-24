from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_effective_profile_includes_support_levels_for_scenario_and_chip() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="STM32F407VG",
    )

    assert profile["scenario_support_level"] == "formal"
    assert profile["chip_support_level"] in {"formal", "experimental", "unsupported"}
