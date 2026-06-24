from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle
from embedded_ai_toolchain.adapters.real.stlink import STLinkAdapter


def test_stlink_adapter_builds_expected_flash_command() -> None:
    command = STLinkAdapter().flash_command("firmware.elf")

    assert command == ["st-flash", "--reset", "write", "firmware.elf", "0x08000000"]


def test_real_command_bundle_uses_stlink_flash_backend() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        flash_backend="stlink",
    )

    assert bundle.command_plan()["flash"] == ["st-flash", "--reset", "write", "firmware.elf", "0x08000000"]
