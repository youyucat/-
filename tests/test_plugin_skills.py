from pathlib import Path
import json


PLUGIN_ROOT = Path("F:/AI-tool/plugins/embedded-ai-toolchain")


def test_plugin_manifest_declares_embedded_skills() -> None:
    payload = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert payload["name"] == "embedded-ai-toolchain"
    assert sorted(payload["skills"]) == [
        "skills/embedded-acceptance-binding",
        "skills/embedded-bootstrap-planning",
        "skills/embedded-change-contract",
        "skills/embedded-coding-standards",
        "skills/embedded-diagnosis",
        "skills/embedded-hardware-acceptance",
        "skills/embedded-intake",
        "skills/embedded-loop",
        "skills/embedded-oracle",
        "skills/embedded-repair",
        "skills/embedded-requirement-intake",
        "skills/embedded-review-gate",
        "skills/embedded-variant-execution",
    ]


def test_embedded_loop_skill_points_to_tool_entrypoint_instead_of_internal_agent_api() -> None:
    content = (PLUGIN_ROOT / "skills" / "embedded-loop" / "SKILL.md").read_text(encoding="utf-8")

    assert "embedded_ai_toolchain.tool_entrypoints.run_loop_tool" in content
    assert "embedded_ai_toolchain.agent_api.run_loop" not in content


def test_readme_includes_claude_codex_entrypoint_usage() -> None:
    content = Path("F:/AI-tool/README.md").read_text(encoding="utf-8")

    assert "tool_entrypoints" in content
    assert "run_bootstrap_and_intake_and_plan_tool" in content
    assert "build_generation_packet_tool" in content
    assert "record_generated_change_tool" in content
    assert "record_hardware_acceptance_tool" in content
    assert "record_hardware_acceptance_from_report_tool" in content
    assert "run_feature_intake_tool" in content
    assert "run_intake_tool" in content
    assert "run_loop_tool" in content
    assert "plan_variant_execution_tool" in content
    assert "Phase 0" in content


def test_embedded_bootstrap_planning_skill_points_to_public_bootstrap_plan_entrypoint() -> None:
    content = (PLUGIN_ROOT / "skills" / "embedded-bootstrap-planning" / "SKILL.md").read_text(encoding="utf-8")

    assert "embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_and_plan_tool" in content
    assert "embedded_ai_toolchain.tool_entrypoints.run_bootstrap_tool" in content
    assert "embedded_ai_toolchain.agent_api" not in content


def test_embedded_variant_execution_skill_points_to_public_variant_planner_entrypoint() -> None:
    content = (PLUGIN_ROOT / "skills" / "embedded-variant-execution" / "SKILL.md").read_text(encoding="utf-8")

    assert "embedded_ai_toolchain.tool_entrypoints.plan_variant_execution_tool" in content
    assert "embedded_ai_toolchain.agent_api" not in content


def test_plugin_manifest_declares_governance_skills() -> None:
    payload = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert "skills/embedded-requirement-intake" in payload["skills"]
    assert "skills/embedded-change-contract" in payload["skills"]
    assert "skills/embedded-coding-standards" in payload["skills"]
    assert "skills/embedded-review-gate" in payload["skills"]
    assert "skills/embedded-acceptance-binding" in payload["skills"]


def test_governance_skills_encode_required_v1_hard_rules() -> None:
    requirement = (PLUGIN_ROOT / "skills" / "embedded-requirement-intake" / "SKILL.md").read_text(encoding="utf-8")
    contract = (PLUGIN_ROOT / "skills" / "embedded-change-contract" / "SKILL.md").read_text(encoding="utf-8")
    coding = (PLUGIN_ROOT / "skills" / "embedded-coding-standards" / "SKILL.md").read_text(encoding="utf-8")
    review = (PLUGIN_ROOT / "skills" / "embedded-review-gate" / "SKILL.md").read_text(encoding="utf-8")
    acceptance = (PLUGIN_ROOT / "skills" / "embedded-acceptance-binding" / "SKILL.md").read_text(encoding="utf-8")

    assert "stop" in requirement.lower() and "unknown" in requirement.lower()
    assert "json" in contract.lower() and "allowed_files" in contract
    assert "do not modify files outside the current `allowed_files` list" in coding
    assert "architecture_profile" in coding
    assert "generation_packet" in coding
    assert "failed review blocks the batch" in review.lower()
    assert "review_packet" in review
    assert "forbidden_targets" in review
    assert "every batch must have an acceptance target" in acceptance.lower()


def test_governance_skills_reference_fixed_entrypoints_and_embedded_ai_paths() -> None:
    requirement = (PLUGIN_ROOT / "skills" / "embedded-requirement-intake" / "SKILL.md").read_text(encoding="utf-8")
    contract = (PLUGIN_ROOT / "skills" / "embedded-change-contract" / "SKILL.md").read_text(encoding="utf-8")
    coding = (PLUGIN_ROOT / "skills" / "embedded-coding-standards" / "SKILL.md").read_text(encoding="utf-8")
    review = (PLUGIN_ROOT / "skills" / "embedded-review-gate" / "SKILL.md").read_text(encoding="utf-8")
    acceptance = (PLUGIN_ROOT / "skills" / "embedded-acceptance-binding" / "SKILL.md").read_text(encoding="utf-8")
    hardware = (PLUGIN_ROOT / "skills" / "embedded-hardware-acceptance" / "SKILL.md").read_text(encoding="utf-8")

    assert "run_bootstrap_tool" in requirement
    assert "run_bootstrap_and_intake_tool" in requirement
    assert "run_intake_tool" in requirement
    assert "run_feature_intake_tool" in requirement
    assert "run_change_contract_tool" in contract
    assert ".embedded_ai/contracts/" in contract
    assert "build_generation_packet_tool" in coding
    assert ".embedded_ai/context/" in coding
    assert "record_generated_change_tool" in coding
    assert ".embedded_ai/workflow/generated-changes/" in coding
    assert "run_loop_tool" in review
    assert ".embedded_ai/contracts/" in review
    assert ".embedded_ai/reports/" in review
    assert ".embedded_ai/workflow/generated-changes/" in review
    assert "run_loop_tool" in acceptance
    assert "record_hardware_acceptance_tool" in hardware
    assert ".embedded_ai/reports/hardware_acceptance_matrix.json" in hardware


def test_embedded_hardware_acceptance_skill_points_to_public_entrypoint() -> None:
    content = (PLUGIN_ROOT / "skills" / "embedded-hardware-acceptance" / "SKILL.md").read_text(encoding="utf-8")

    assert "embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_tool" in content
    assert "embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_from_report_tool" in content
    assert "formal real-hardware matrix" in content.lower()


def test_governance_skills_are_command_style_and_stop_on_violation() -> None:
    requirement = (PLUGIN_ROOT / "skills" / "embedded-requirement-intake" / "SKILL.md").read_text(encoding="utf-8")
    contract = (PLUGIN_ROOT / "skills" / "embedded-change-contract" / "SKILL.md").read_text(encoding="utf-8")
    coding = (PLUGIN_ROOT / "skills" / "embedded-coding-standards" / "SKILL.md").read_text(encoding="utf-8")
    review = (PLUGIN_ROOT / "skills" / "embedded-review-gate" / "SKILL.md").read_text(encoding="utf-8")
    acceptance = (PLUGIN_ROOT / "skills" / "embedded-acceptance-binding" / "SKILL.md").read_text(encoding="utf-8")

    assert "must" in requirement.lower()
    assert "must" in contract.lower()
    assert "must" in coding.lower()
    assert "must" in review.lower()
    assert "must" in acceptance.lower()
    assert "stop" in requirement.lower()
    assert "stop" in contract.lower()
    assert "stop" in coding.lower()
    assert "stop" in review.lower()
    assert "stop" in acceptance.lower()
