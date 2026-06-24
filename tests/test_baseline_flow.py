from pathlib import Path

import json

from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
from embedded_ai_toolchain.domain.models import AIExecutionManifest, OracleDefinition, ToolchainManifest
from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter
from embedded_ai_toolchain.tool_entrypoints import run_intake_tool


def test_run_intake_tool_marks_project_as_pending_first_baseline_when_no_baseline_exists(
    tmp_path: Path,
) -> None:
    payload = run_intake_tool(
        {
            "project_name": "demo",
            "project_root": str(tmp_path),
            "chip_name": "STM32F103C8T6",
            "package": "LQFP48",
            "flash_kb": 64,
            "ram_kb": 20,
            "debug_interface": "swd",
            "clock_source": "hse",
            "pin_map": {"uart1_tx": "PA9", "uart1_rx": "PA10"},
            "toolchain_name": "arm-gcc",
            "verification_mode": "serial+tcp",
            "governance_mode": "checkpoint",
            "auto_repair_scope": ["build_config"],
            "unknowns": [],
            "baseline_path": None,
        }
    )

    assert payload["cold_start"] is True
    assert payload["phase0"]["baseline_confirmation"]["requires_establishment"] is True
    assert payload["baseline_candidate"]["status"] == "missing"


def test_cold_start_executor_persists_baseline_record_with_fingerprints(tmp_path: Path) -> None:
    records_dir = tmp_path / "records"
    executor = LoopExecutor(
        MockAdapterBundle(success=True),
        run_record_writer=RunRecordWriter(records_dir),
        toolchain_manifest=ToolchainManifest(
            schema_version="1.0",
            toolchain_name="arm-gcc",
            gcc_version="13.2.1",
            openocd_version="0.12.0",
            build_system="make",
        ),
        oracle_definition=OracleDefinition(
            schema_version="1.0",
            oracle_version="oracle-2026-06-19",
            validation_script="verify.py",
            success_criteria=["tcp heartbeat"],
            updated_by="tester",
            update_reason="baseline",
        ),
        ai_execution_manifest=AIExecutionManifest(
            schema_version="1.0",
            model_name="gpt-5",
            provider="openai",
            prompt_version="v1",
            reviewer_enabled=True,
        ),
    )

    result = executor.run(cold_start=True)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["baseline"]["baseline_id"]
    assert payload["baseline"]["toolchain_fingerprint"]
    assert payload["baseline"]["ai_fingerprint"]
    baseline_path = records_dir.parent / "baselines" / f"{payload['baseline']['baseline_id']}.json"
    assert baseline_path.exists()
