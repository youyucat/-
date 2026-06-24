from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import run_intake_tool


def test_run_intake_tool_returns_phase0_gate_records(tmp_path: Path) -> None:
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

    assert payload["phase0"]["project_intake"]["complete"] is True
    assert payload["phase0"]["target_confirmation"]["complete"] is True
    assert payload["phase0"]["constraint_confirmation"]["complete"] is True
    assert payload["phase0"]["baseline_confirmation"]["cold_start"] is True
