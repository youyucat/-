from pathlib import Path

from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def test_run_intake_preserves_unknowns_and_phase0_completion_status(tmp_path: Path) -> None:
    result = run_intake(
        IntakeRequest(
            project_name="demo",
            project_root=tmp_path,
            chip_name="STM32F103C8T6",
            package="LQFP48",
            flash_kb=64,
            ram_kb=20,
            debug_interface="swd",
            clock_source="hse",
            pin_map={"uart1_tx": "PA9"},
            toolchain_name="arm-gcc",
            verification_mode="serial+tcp",
            governance_mode="checkpoint",
            auto_repair_scope=["build_config"],
            unknowns=[
                {
                    "schema_version": "1.0",
                    "key": "tcp_contract",
                    "severity": "warning",
                    "question": "Confirm the TCP verification contract.",
                }
            ],
            baseline_path=None,
        )
    )

    assert result.can_proceed is True
    assert result.phase0.baseline_confirmation.requires_establishment is True
    assert result.unknowns[0].key == "tcp_contract"
