from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.tool_entrypoints import record_generated_change_tool


def test_run_loop_writes_review_artifact_into_governance_workspace(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    assert result.run_record_path is not None
    review_artifacts = list((tmp_path / ".embedded_ai" / "contracts").glob("review-*.json"))
    assert len(review_artifacts) == 1
    payload = json.loads(review_artifacts[0].read_text(encoding="utf-8"))
    assert payload["review"]["attempted"] is True
    assert "governor" in payload


def test_review_artifact_contains_layered_inputs_checks_and_decisions(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    assert result.run_record_path is not None
    review_artifact = next((tmp_path / ".embedded_ai" / "contracts").glob("review-*.json"))
    payload = json.loads(review_artifact.read_text(encoding="utf-8"))
    assert "inputs" in payload
    assert "checks" in payload
    assert "decisions" in payload


def test_review_artifact_contains_contract_generation_and_handoff_sections(tmp_path: Path) -> None:
    generated = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "claude", "model": "sonnet"},
            "changed_files": ["App/uart_cmd.c"],
            "change_summary_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
        }
    )
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            change_contract={
                "batch_id": "uart-status-001",
                "goal": "Add UART status reporting",
                "batch_goal": "Implement parser branch",
                "allowed_files": ["App/uart_cmd.c"],
                "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
                "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
                "constraints": ["Do not modify vendor HAL"],
                "risk_level": "medium",
                "stop_conditions": ["If more files are needed, stop and expand contract"],
                "inputs": {"chip_family": "stm32f4", "execution_model": "freertos"},
            },
            generated_change_artifact_path=Path(generated["artifact_path"]),
        )
    )

    assert result.run_record_path is not None
    review_artifact = next((tmp_path / ".embedded_ai" / "contracts").glob("review-*.json"))
    payload = json.loads(review_artifact.read_text(encoding="utf-8"))

    assert payload["schema_version"] == "2"
    assert payload["batch"]["batch_id"] == "uart-status-001"
    assert payload["generation"]["generation_packet"]["allowed_files"] == ["App/uart_cmd.c"]
    assert payload["contract"]["acceptance_target"]["expect"] == "STATUS:OK"
    assert payload["inputs"]["generated_change_record"]["generator"]["agent"] == "claude"
    assert payload["inputs"]["generated_change_record"]["batch_id"] == "uart-status-001"
    assert payload["inputs"]["generated_change_record"]["changed_files"] == ["App/uart_cmd.c"]
    assert payload["handoff"]["next_stage"] in {"build", "blocked"}
