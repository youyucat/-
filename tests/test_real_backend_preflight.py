from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_blocks_real_flash_when_preflight_chip_identity_is_missing(tmp_path) -> None:
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            adapter_mode="real",
            execution_mode="execute",
            approval_granted=True,
            makefile="Makefile",
            board_cfg="board.cfg",
            firmware_elf="firmware.elf",
            serial_port="COM3",
            serial_baudrate=115200,
            tcp_host="127.0.0.1",
            tcp_port=9000,
        )
    )

    assert result.final_state == "blocked"
