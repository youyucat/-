from pathlib import Path

from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def test_run_intake_returns_structured_stop_when_blocking_unknown_exists(tmp_path: Path) -> None:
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
                    "key": "pin_map_complete",
                    "severity": "blocking",
                    "question": "Confirm all peripheral pin mappings.",
                }
            ],
            baseline_path=None,
        )
    )

    assert result.can_proceed is False
    assert result.blocking_unknown_keys == ["pin_map_complete"]
    assert result.next_action == "resolve_unknowns"
