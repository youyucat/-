import json
from pathlib import Path

from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from tests.test_executor_mocked_loop import (
    CapturingDiagnosisService,
    CapturingRunRecordWriter,
    ConfigurableRepairService,
    SequencedMockAdapterBundle,
)


def test_failed_repair_attempt_is_marked_for_rollback_metadata(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False])
    writer = CapturingRunRecordWriter(tmp_path / "records")
    diagnosis_service = CapturingDiagnosisService()
    repair_service = ConfigurableRepairService(bundle, ok=False, summary="repair failed")
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 1, "allowed_scope": ["build_config"]},
        generated_change_record={
            "patch_hunks": [
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "hunks": [
                        {
                            "removed_lines": ["old"],
                            "added_lines": ["new"],
                            "context_lines": [],
                        }
                    ],
                }
            ]
        },
    )

    result = executor.run()

    assert result.final_state == "repair"
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["repair_attempts"][0]["rolled_back"] is True
    assert payload["repair_attempts"][0]["rollback"]["evidence_bindings"][0]["path"] == "App/uart_cmd.c"
    rollback_path = Path(payload["repair_attempts"][0]["rollback"]["path"])
    rollback_payload = json.loads(rollback_path.read_text(encoding="utf-8"))
    assert rollback_payload["evidence_bindings"][0]["path"] == "App/uart_cmd.c"
