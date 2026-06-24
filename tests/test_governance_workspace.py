from pathlib import Path
import json

from embedded_ai_toolchain.contracts.change_contract_api import ChangeContractRequest
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def test_governance_workspace_persists_change_contract_under_embedded_ai_contracts(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)
    request = ChangeContractRequest(
        batch_id="uart-status-001",
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c"],
        change_intent_by_file={"App/uart_cmd.c": "Add STATUS command parser branch"},
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
    )

    path = workspace.write_change_contract(request)

    assert path == tmp_path / ".embedded_ai" / "contracts" / "uart-status-001.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["batch_id"] == "uart-status-001"


def test_governance_workspace_persists_run_report_under_embedded_ai_reports(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    path = workspace.write_report(
        "run-001",
        {
            "schema_version": "1",
            "final_state": "terminate",
        },
    )

    assert path == tmp_path / ".embedded_ai" / "reports" / "run-001.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["final_state"] == "terminate"


def test_governance_workspace_generates_root_bridge_files(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    agents_path, claude_path = workspace.write_bridge_files()

    assert agents_path == tmp_path / "AGENTS.md"
    assert claude_path == tmp_path / "CLAUDE.md"
    assert ".embedded_ai/bridge/AGENTS.md" in agents_path.read_text(encoding="utf-8")
    assert ".embedded_ai/bridge/CLAUDE.md" in claude_path.read_text(encoding="utf-8")
    assert (tmp_path / ".embedded_ai" / "bridge" / "AGENTS.md").exists()
    assert (tmp_path / ".embedded_ai" / "bridge" / "CLAUDE.md").exists()


def test_governance_workspace_preserves_existing_root_bridge_content(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)
    agents_path = tmp_path / "AGENTS.md"
    agents_path.write_text("# User Notes\n\nKeep this.\n", encoding="utf-8")

    workspace.write_bridge_files()

    content = agents_path.read_text(encoding="utf-8")
    assert "# User Notes" in content
    assert "Keep this." in content
    assert content.count("embedded-ai:begin") == 1
    assert ".embedded_ai/bridge/AGENTS.md" in content


def test_governance_workspace_persists_context_with_confirmed_unknowns_and_last_question(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    path = workspace.write_context(
        {
            "schema_version": "1",
            "confirmed_facts": {"chip_name": "STM32F411RET6"},
            "unknowns": [{"key": "lcd_reset_pin", "severity": "blocking"}],
            "last_question": "Confirm LCD reset pin",
        }
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["confirmed_facts"]["chip_name"] == "STM32F411RET6"
    assert payload["unknowns"][0]["key"] == "lcd_reset_pin"
    assert payload["last_question"] == "Confirm LCD reset pin"


def test_governance_workspace_persists_feature_context_separately(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    path = workspace.write_feature_context(
        {
            "schema_version": "1",
            "can_proceed": False,
            "blocking_unknown_keys": ["display_controller"],
            "confirmed_facts": {"feature_type": "display_game"},
            "unknowns": [{"key": "display_controller", "severity": "blocking"}],
        }
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert path == tmp_path / ".embedded_ai" / "context" / "feature-current.json"
    assert payload["confirmed_facts"]["feature_type"] == "display_game"
    assert payload["blocking_unknown_keys"] == ["display_controller"]


def test_governance_workspace_persists_workflow_current_and_history(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    current_path, history_path = workspace.write_workflow_snapshot(
        "snapshot-001",
        {
            "schema_version": "1",
            "build_backend": "keil-mdk",
            "flash_backend": "jlink",
            "verification_mode": "serial",
        },
    )

    assert current_path == tmp_path / ".embedded_ai" / "workflow" / "current.json"
    assert history_path == tmp_path / ".embedded_ai" / "workflow" / "history" / "snapshot-001.json"


def test_governance_workspace_persists_generation_packet_under_workflow_generation(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    current_path, history_path = workspace.write_generation_packet(
        "uart-status-001",
        {
            "schema_version": "1",
            "batch_id": "uart-status-001",
            "feature_goal": "Add UART status reporting",
            "generation_packet": {"allowed_files": ["App/uart_cmd.c"]},
        },
    )

    assert current_path == tmp_path / ".embedded_ai" / "workflow" / "generation-current.json"
    assert history_path == tmp_path / ".embedded_ai" / "workflow" / "generation-history" / "uart-status-001.json"
    payload = json.loads(history_path.read_text(encoding="utf-8"))
    assert payload["batch_id"] == "uart-status-001"
    assert payload["generation_packet"]["allowed_files"] == ["App/uart_cmd.c"]


def test_governance_workspace_persists_generated_change_record_under_workflow_generated_changes(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    path = workspace.write_generated_change_record(
        "uart-status-001",
        {
            "schema_version": "1",
            "batch_id": "uart-status-001",
            "generator": {"agent": "codex", "model": "gpt-5"},
            "changed_files": ["App/uart_cmd.c"],
            "change_summary_by_file": {"App/uart_cmd.c": "Added STATUS parser branch"},
        },
    )

    assert path == tmp_path / ".embedded_ai" / "workflow" / "generated-changes" / "uart-status-001.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["generator"]["agent"] == "codex"
    assert payload["changed_files"] == ["App/uart_cmd.c"]


def test_governance_workspace_can_snapshot_and_diff_workspace_state(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)
    app_file = tmp_path / "App" / "uart_cmd.c"
    app_file.parent.mkdir(parents=True)
    app_file.write_text("v1\n", encoding="utf-8")
    delete_file = tmp_path / "App" / "old.c"
    delete_file.write_text("old\n", encoding="utf-8")

    baseline_path = workspace.write_generation_baseline("uart-status-001")

    app_file.write_text("v2\n", encoding="utf-8")
    extra_file = tmp_path / "App" / "uart_cmd.h"
    extra_file.write_text("new\n", encoding="utf-8")
    delete_file.unlink()

    changed_files = workspace.compute_workspace_diff("uart-status-001")
    diff = workspace.compute_workspace_diff_detail("uart-status-001")
    diff_entries = workspace.compute_workspace_diff_entries("uart-status-001")
    patch_hunks = workspace.compute_workspace_patch_hunks("uart-status-001")
    assert baseline_path == tmp_path / ".embedded_ai" / "workflow" / "generation-baselines" / "uart-status-001.json"
    assert changed_files == ["App/old.c", "App/uart_cmd.c", "App/uart_cmd.h"]
    assert diff == {
        "added": ["App/uart_cmd.h"],
        "modified": ["App/uart_cmd.c"],
        "deleted": ["App/old.c"],
    }
    assert [entry["path"] for entry in diff_entries] == ["App/old.c", "App/uart_cmd.c", "App/uart_cmd.h"]
    assert [entry["status"] for entry in diff_entries] == ["deleted", "modified", "added"]
    assert diff_entries[0]["before_hash"] is not None and diff_entries[0]["after_hash"] is None
    assert diff_entries[1]["before_hash"] is not None and diff_entries[1]["after_hash"] is not None
    assert diff_entries[1]["before_hash"] != diff_entries[1]["after_hash"]
    assert diff_entries[2]["before_hash"] is None and diff_entries[2]["after_hash"] is not None
    assert [entry["path"] for entry in patch_hunks] == ["App/old.c", "App/uart_cmd.c", "App/uart_cmd.h"]
    assert patch_hunks[0]["status"] == "deleted"
    assert patch_hunks[1]["status"] == "modified"
    assert patch_hunks[2]["status"] == "added"
    assert patch_hunks[1]["hunks"][0]["removed_lines"] == ["v1"]
    assert patch_hunks[1]["hunks"][0]["added_lines"] == ["v2"]
