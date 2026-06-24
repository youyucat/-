from pathlib import Path
import subprocess

from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle
from embedded_ai_toolchain.adapters.real.jlink import JLinkAdapter


def test_jlink_adapter_builds_expected_flash_command(tmp_path: Path) -> None:
    elf = tmp_path / "firmware.elf"
    elf.write_bytes(b"\x7fELF")
    command = JLinkAdapter().flash_command(str(elf))

    script = tmp_path / "flash.jlink"
    assert command == ["JLinkExe", "-CommandFile", str(script), "-if", "SWD", "-speed", "1000"]
    assert script.exists()


def test_jlink_adapter_supports_explicit_executable_and_device_script(tmp_path: Path) -> None:
    elf = tmp_path / "firmware.elf"
    elf.write_bytes(b"\x7fELF")
    command = JLinkAdapter().flash_command(
        str(elf),
        jlink_executable=r"C:\Program Files (x86)\SEGGER\JLink_V512\JLink.exe",
        device="STM32F103RC",
        interface="SWD",
        speed_khz=4000,
    )

    script = tmp_path / "flash.jlink"
    assert command == [
        r"C:\Program Files (x86)\SEGGER\JLink_V512\JLink.exe",
        "-CommandFile",
        str(script),
        "-device",
        "STM32F103RC",
        "-if",
        "SWD",
        "-speed",
        "4000",
    ]

    content = script.read_text(encoding="ascii")
    lines = content.splitlines()
    assert lines == [
        "device STM32F103RC",
        "si SWD",
        "speed 4000",
        "RSetType 0",
        "connect",
        "r",
        f"loadfile {elf.resolve()}",
        "r",
        "g",
        "exit",
    ]


def test_real_command_bundle_uses_jlink_flash_backend(tmp_path: Path) -> None:
    elf = tmp_path / "firmware.elf"
    elf.write_bytes(b"\x7fELF")
    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf=str(elf),
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        flash_backend="jlink",
    )

    plan = bundle.command_plan()
    assert plan["flash"][0] == "JLinkExe"
    assert "-CommandFile" in plan["flash"]
    assert "-if" in plan["flash"]
    assert "SWD" in plan["flash"]
    assert "-speed" in plan["flash"]
    assert "1000" in plan["flash"]


def test_real_command_bundle_records_jlink_stdout_in_flash_error_summary(tmp_path: Path, monkeypatch) -> None:
    elf = tmp_path / "firmware.elf"
    elf.write_bytes(b"\x7fELF")
    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf=str(elf),
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        flash_backend="jlink",
        execution_mode="execute",
        stage_execution={"build": "dry_run", "flash": "execute", "verify": "dry_run"},
        target_device="STM32F103RC",
    )

    def fake_flash_execute(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            ["JLinkExe", "-CommandFile", str(tmp_path / "flash.jlink")],
            143,
            stdout="SEGGER: target connection failed",
            stderr="",
        )

    monkeypatch.setattr(bundle.jlink, "flash_execute", fake_flash_execute)

    result = bundle.flash()

    assert result.ok is False
    assert bundle.error_summary()["flash"]["stdout"] == "SEGGER: target connection failed"
