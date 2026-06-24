from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.evidence import EvidenceRecord, RepairAttemptRecord, TimelineMeta
from embedded_ai_toolchain.contracts.patch_plan import PatchPlan
from embedded_ai_toolchain.contracts.rollback import RollbackRecord
from embedded_ai_toolchain.contracts.run_record import RunRecord
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


def test_run_loop_records_timestamps_and_evidence_paths(tmp_path: Path) -> None:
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
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["timeline_meta"]["started_at"]
    assert payload["timeline_meta"]["finished_at"]
    assert payload["evidence"]["raw_paths"] == []
    assert payload["repair_attempts"] == []


def test_run_record_writer_serializes_typed_evidence_and_repair_attempts(tmp_path: Path) -> None:
    writer = RunRecordWriter(tmp_path / "records")

    path = writer.write(
        run_id="run-1",
        payload={
            "final_state": "terminate",
            "timeline_meta": TimelineMeta(started_at="2026-06-19T00:00:00Z", finished_at="2026-06-19T00:00:01Z"),
            "evidence": EvidenceRecord(raw_paths=["logs/verify.log"], summaries=["verify failed"]),
            "repair_attempts": [
                RepairAttemptRecord(
                    cycle=1,
                    summary="repair applied",
                    rolled_back=False,
                    patch_plan=PatchPlan(
                        allowed_scope=["verify_config"],
                        intended_change="repair tcp verification within approved scope",
                        risk_level="medium",
                    ),
                    stop_reason=None,
                    rollback=RollbackRecord(
                        snapshot_id="snapshot-1",
                        triggered_by="repair_failure",
                        applied=True,
                        evidence_bindings=[
                            {
                                "path": "App/uart_cmd.c",
                                "status": "modified",
                                "hunk_count": 1,
                            }
                        ],
                    ),
                )
            ],
        },
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["timeline_meta"]["started_at"] == "2026-06-19T00:00:00Z"
    assert payload["evidence"]["raw_paths"] == ["logs/verify.log"]
    assert payload["repair_attempts"][0]["patch_plan"]["allowed_scope"] == ["verify_config"]
    assert payload["repair_attempts"][0]["rollback"]["evidence_bindings"][0]["path"] == "App/uart_cmd.c"


def test_run_record_writer_accepts_typed_run_record_model(tmp_path: Path) -> None:
    writer = RunRecordWriter(tmp_path / "records")

    path = writer.write_model(
        RunRecord(
            schema_version="1",
            run_id="run-2",
            final_state="terminate",
            cold_start=False,
            requires_approval=False,
            timeline=[],
            timeline_meta=TimelineMeta(
                started_at="2026-06-19T00:00:00Z",
                finished_at="2026-06-19T00:00:01Z",
            ),
            evidence=EvidenceRecord(raw_paths=[], summaries=[]),
            repair_attempts=[],
            runtime_agents=[],
            supervision_chain=[],
            recovery={},
        )
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1"
    assert payload["run_id"] == "run-2"
    assert payload["final_state"] == "terminate"


def test_run_loop_records_generated_change_artifact_reference_for_governed_batch(tmp_path: Path) -> None:
    from embedded_ai_toolchain.tool_entrypoints import record_generated_change_tool

    generated = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "codex", "model": "gpt-5"},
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
            },
            generated_change_artifact_path=Path(generated["artifact_path"]),
        )
    )

    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["generated_change_record"]["batch_id"] == "uart-status-001"
    assert payload["generated_change_record"]["artifact_path"].replace("\\", "/").endswith(
        ".embedded_ai/workflow/generated-changes/uart-status-001.json"
    )


def test_run_loop_repair_attempt_binds_patch_plan_to_generated_patch_hunks(tmp_path: Path) -> None:
    from embedded_ai_toolchain.tool_entrypoints import build_generation_packet_tool, record_generated_change_tool

    app_file = tmp_path / "App" / "uart_cmd.c"
    app_file.parent.mkdir(parents=True)
    app_file.write_text("before\n", encoding="utf-8")
    build_generation_packet_tool(
        {
            "project_root": str(tmp_path),
            "change_contract": {
                "batch_id": "uart-status-001",
                "goal": "Add UART status reporting",
                "batch_goal": "Implement parser branch",
                "allowed_files": ["App/uart_cmd.c"],
                "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
                "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
                "constraints": ["Do not modify vendor HAL"],
                "risk_level": "medium",
                "stop_conditions": ["If more files are needed, stop and expand contract"],
            },
        }
    )
    app_file.write_text("after\n", encoding="utf-8")
    generated = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "codex", "model": "gpt-5"},
            "changed_files": ["App/uart_cmd.c"],
            "change_summary_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
        }
    )

    result = run_loop(
        LoopRequest(
            success=False,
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
            },
            generated_change_artifact_path=Path(generated["artifact_path"]),
        )
    )

    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["repair_attempts"][0]["patch_plan"]["evidence_bindings"][0]["path"] == "App/uart_cmd.c"
    assert payload["repair_attempts"][0]["patch_plan"]["evidence_bindings"][0]["hunk_count"] == 1
