from pathlib import Path

from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_support_boundary_for_unknown_chip_is_not_formal() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="UNKNOWN-CHIP",
    )

    assert profile["chip_support_level"] != "formal"


def test_readme_and_loop_skill_expose_support_boundary_terms() -> None:
    readme = Path("F:/AI-tool/README.md").read_text(encoding="utf-8")
    loop_skill = Path("F:/AI-tool/plugins/embedded-ai-toolchain/skills/embedded-loop/SKILL.md").read_text(encoding="utf-8")

    assert "formal support" in readme.lower()
    assert "experimental support" in readme.lower()
    assert "manual-only" in readme.lower()
    assert "formal support" in loop_skill.lower()


def test_readme_and_intake_skill_document_bootstrap_and_acceptance_variant() -> None:
    readme = Path("F:/AI-tool/README.md").read_text(encoding="utf-8")
    intake_skill = Path("F:/AI-tool/plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md").read_text(
        encoding="utf-8"
    )

    assert "bootstrap" in readme.lower()
    assert "acceptance variant" in readme.lower()
    assert "bootstrap" in intake_skill.lower()
