from pathlib import Path

import pytest
from embedded_ai_toolchain.adapters.command_runner import CommandRunner
from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle
from embedded_ai_toolchain.adapters.real.keil_mdk import KeilMdkAdapter


def test_keil_adapter_builds_uv4_command(tmp_path: Path) -> None:
    project = tmp_path / "demo.uvprojx"
    project.write_text("<Project />", encoding="utf-8")

    command = KeilMdkAdapter().build_command(str(project), uv4_executable=r"C:\Keil\UV4\UV4.exe")

    assert command == [r"C:\Keil\UV4\UV4.exe", "-b", str(project)]


def test_keil_adapter_prefers_existing_hex_before_axf() -> None:
    artifacts = {
        "hex": r"F:\demo\MDK-ARM\output\demo.hex",
        "axf": r"F:\demo\MDK-ARM\output\demo.axf",
    }

    selected = KeilMdkAdapter().select_flash_artifact(artifacts)

    assert selected == r"F:\demo\MDK-ARM\output\demo.hex"


def test_real_command_bundle_defaults_uvprojx_to_arm_gcc_without_explicit_backend() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="MDK-ARM/demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf="MDK-ARM/output/demo.hex",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    assert bundle.command_plan()["build"] == ["make", "-f", "MDK-ARM/demo.uvprojx"]


def test_real_command_bundle_uses_explicit_keil_build_backend_for_non_uvprojx_target() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="build-target",
        board_cfg="board.cfg",
        firmware_elf="MDK-ARM/output/demo.hex",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        make_executable=r"C:\Keil\UV4\UV4.exe",
        build_backend="keil-mdk",
    )

    assert bundle.command_plan()["build"] == [r"C:\Keil\UV4\UV4.exe", "-b", "build-target"]


def test_real_command_bundle_keeps_arm_gcc_when_uvprojx_path_lacks_keil_backend() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="MDK-ARM/demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf="MDK-ARM/output/demo.hex",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        build_backend="arm-gcc",
    )

    assert bundle.command_plan()["build"] == ["make", "-f", "MDK-ARM/demo.uvprojx"]


def test_real_command_bundle_rejects_unknown_build_backend() -> None:
    with pytest.raises(ValueError, match="Unsupported build_backend"):
        RealCommandAdapterBundle(
            makefile="Makefile",
            board_cfg="board.cfg",
            firmware_elf="firmware.elf",
            serial_port="COM3",
            serial_baudrate=115200,
            tcp_host="127.0.0.1",
            tcp_port=9000,
            build_backend="bazel",
        )


def test_real_command_bundle_skips_keil_build_when_existing_artifact_is_present(tmp_path: Path) -> None:
    firmware = tmp_path / "firmware.hex"
    firmware.write_text("hex", encoding="utf-8")
    bundle = RealCommandAdapterBundle(
        makefile="MDK-ARM/demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf=str(firmware),
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        build_backend="keil-mdk",
    )

    result = bundle.build()

    assert result.ok is True
    assert result.detail == f"skip-build: existing artifact {str(firmware).replace('\\', '/')}"


def test_real_command_bundle_executes_serial_only_verify_without_tcp(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def fake_executor(command: list[str]):
        calls.append(command)
        from subprocess import CompletedProcess

        return CompletedProcess(command, 0, stdout="ok", stderr="")

    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.hex",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="",
        tcp_port=0,
        serial_expect="this is log task",
        execution_mode="execute",
        stage_execution={"build": "dry_run", "flash": "dry_run", "verify": "execute"},
        command_runner=CommandRunner(executor=fake_executor),
    )

    result = bundle.verify()

    assert result.ok is True
    assert len(calls) == 1
    assert "embedded_ai_toolchain.tools.serial_capture" in calls[0]


def test_real_command_bundle_retries_serial_only_verify_once_before_failing(tmp_path: Path) -> None:
    attempts: list[list[str]] = []

    def fake_executor(command: list[str]):
        attempts.append(command)
        from subprocess import CompletedProcess

        if len(attempts) == 1:
            return CompletedProcess(command, 1, stdout="", stderr="pattern not found: this is log task")
        return CompletedProcess(command, 0, stdout="this is log task\r\n", stderr="")

    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.hex",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="",
        tcp_port=0,
        serial_expect="this is log task",
        execution_mode="execute",
        stage_execution={"build": "dry_run", "flash": "dry_run", "verify": "execute"},
        command_runner=CommandRunner(executor=fake_executor),
    )

    result = bundle.verify()

    assert result.ok is True
    assert len(attempts) == 2
    trace = bundle.execution_trace()
    assert [item["stage"] for item in trace] == ["verify_serial", "verify_serial"]
    assert [item["returncode"] for item in trace] == [1, 0]


def test_real_command_bundle_records_all_serial_retry_failures(tmp_path: Path) -> None:
    attempts: list[list[str]] = []

    def fake_executor(command: list[str]):
        attempts.append(command)
        from subprocess import CompletedProcess

        return CompletedProcess(command, 1, stdout="", stderr="pattern not found: this is log task")

    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.hex",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="",
        tcp_port=0,
        serial_expect="this is log task",
        execution_mode="execute",
        stage_execution={"build": "dry_run", "flash": "dry_run", "verify": "execute"},
        command_runner=CommandRunner(executor=fake_executor),
    )

    result = bundle.verify()

    assert result.ok is False
    assert len(attempts) == 2
    verify_error = bundle.error_summary()["verify"]
    assert verify_error["serial"]["returncode"] == 1
    assert len(verify_error["serial_attempts"]) == 2
    assert [item["returncode"] for item in verify_error["serial_attempts"]] == [1, 1]


def test_real_command_bundle_marks_repeated_empty_serial_failures_as_no_data(tmp_path: Path) -> None:
    attempts: list[list[str]] = []

    def fake_executor(command: list[str]):
        attempts.append(command)
        from subprocess import CompletedProcess

        return CompletedProcess(command, 1, stdout="", stderr="pattern not found: this is log task")

    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.hex",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="",
        tcp_port=0,
        serial_expect="this is log task",
        execution_mode="execute",
        stage_execution={"build": "dry_run", "flash": "dry_run", "verify": "execute"},
        command_runner=CommandRunner(executor=fake_executor),
    )

    result = bundle.verify()

    assert result.ok is False
    assert len(attempts) == 2
    verify_error = bundle.error_summary()["verify"]
    assert verify_error["detail"] == "no serial data captured before timeout after 2 attempts"
