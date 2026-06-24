import subprocess

from embedded_ai_toolchain.adapters.command_runner import CommandRunner, RecordingCommandRunner
from embedded_ai_toolchain.adapters.runner_factory import RunnerFactory
from embedded_ai_toolchain.adapters.runner_policy import RunnerDecision, RunnerPolicy
from embedded_ai_toolchain.adapters.real.arm_gcc import ArmGccAdapter
from embedded_ai_toolchain.adapters.real.openocd import OpenOcdAdapter
from embedded_ai_toolchain.adapters.real.serial_capture import SerialCaptureAdapter
from embedded_ai_toolchain.adapters.real.tcp_verify import TcpVerifyAdapter
from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle


def test_arm_gcc_command_builder() -> None:
    cmd = ArmGccAdapter().build_command("Makefile")
    assert cmd == ["make", "-f", "Makefile"]


def test_arm_gcc_command_builder_supports_custom_make_executable() -> None:
    cmd = ArmGccAdapter().build_command("Makefile", make_executable=r"C:\tools\make.exe")
    assert cmd == [r"C:\tools\make.exe", "-f", "Makefile"]


def test_openocd_command_builder() -> None:
    cmd = OpenOcdAdapter().flash_command("board.cfg", "firmware.elf")
    assert cmd == ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"]


def test_serial_capture_command_builder() -> None:
    cmd = SerialCaptureAdapter().capture_command("COM3", 115200)
    assert cmd[1:3] == ["-m", "embedded_ai_toolchain.tools.serial_capture"]
    assert "--port" in cmd and "COM3" in cmd
    assert "--baudrate" in cmd and "115200" in cmd


def test_tcp_verify_command_builder() -> None:
    cmd = TcpVerifyAdapter().verify_command("127.0.0.1", 9000)
    assert cmd[1:3] == ["-m", "embedded_ai_toolchain.tools.tcp_verify"]
    assert "--host" in cmd and "127.0.0.1" in cmd
    assert "--port" in cmd and "9000" in cmd


def test_verify_command_builders_include_expectation_when_requested() -> None:
    serial_cmd = SerialCaptureAdapter().capture_command("COM3", 115200, expect="BOOT:OK")
    tcp_cmd = TcpVerifyAdapter().verify_command("127.0.0.1", 9000, expect="HEARTBEAT:OK")

    assert "--expect" in serial_cmd and "BOOT:OK" in serial_cmd
    assert "--expect" in tcp_cmd and "HEARTBEAT:OK" in tcp_cmd


def test_real_command_bundle_uses_custom_make_executable() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        make_executable=r"C:\tools\make.exe",
    )

    assert bundle.command_plan()["build"] == [r"C:\tools\make.exe", "-f", "Makefile"]


def test_command_runner_uses_text_capture_without_check(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        captured["check"] = check
        captured["text"] = text
        captured["capture_output"] = capture_output
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = CommandRunner().run(["make", "-f", "Makefile"])

    assert result.returncode == 0
    assert captured == {
        "command": ["make", "-f", "Makefile"],
        "check": False,
        "text": True,
        "capture_output": True,
    }


def test_command_runner_supports_injected_executor() -> None:
    captured: dict[str, object] = {}

    def fake_executor(command: list[str]) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        return subprocess.CompletedProcess(command, 0, stdout="fake", stderr="")

    runner = CommandRunner(executor=fake_executor)
    result = runner.run(["openocd", "-f", "board.cfg"])

    assert result.stdout == "fake"
    assert captured["command"] == ["openocd", "-f", "board.cfg"]


def test_runner_factory_returns_none_for_mock_mode() -> None:
    runner = RunnerFactory().create(adapter_mode="mock", execution_mode="dry_run", approval_granted=False, runner_backend="recording")
    assert runner is None


def test_runner_factory_returns_none_for_real_dry_run() -> None:
    runner = RunnerFactory().create(adapter_mode="real", execution_mode="dry_run", approval_granted=False, runner_backend="recording")
    assert runner is None


def test_runner_factory_returns_recording_runner_for_real_execute_after_approval() -> None:
    runner = RunnerFactory().create(adapter_mode="real", execution_mode="execute", approval_granted=True, runner_backend="recording")
    assert isinstance(runner, RecordingCommandRunner)


def test_runner_policy_returns_default_loop_action_for_mock_mode() -> None:
    decision = RunnerPolicy().decide(adapter_mode="mock", execution_mode="dry_run", approval_granted=False, runner_backend="recording")
    assert decision == RunnerDecision(policy_action="execute_loop", runner_kind="none")


def test_runner_policy_returns_real_execute_action_before_approval() -> None:
    decision = RunnerPolicy().decide(adapter_mode="real", execution_mode="execute", approval_granted=False, runner_backend="recording")
    assert decision == RunnerDecision(
        policy_action="execute_real_loop",
        runner_kind="none",
        stage_execution={"build": "execute", "flash": "execute", "verify": "execute"},
    )


def test_runner_policy_returns_recording_runner_after_approval() -> None:
    decision = RunnerPolicy().decide(adapter_mode="real", execution_mode="execute", approval_granted=True, runner_backend="recording")
    assert decision == RunnerDecision(
        policy_action="execute_loop",
        runner_kind="recording",
        stage_execution={"build": "execute", "flash": "execute", "verify": "execute"},
    )


def test_runner_policy_returns_subprocess_runner_after_approval_when_requested() -> None:
    decision = RunnerPolicy().decide(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build"],
        stage_approvals={"build": True},
        runner_backend="subprocess_real",
    )
    assert decision.policy_action == "execute_loop"
    assert decision.runner_kind == "subprocess_real"
    assert decision.stage_execution == {"build": "execute", "flash": "dry_run", "verify": "dry_run"}


def test_runner_policy_marks_flash_as_pending_approval_when_requested_without_stage_approval() -> None:
    decision = RunnerPolicy().decide(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True},
        runner_backend="subprocess_real",
    )

    assert decision.policy_action == "execute_real_flash"
    assert decision.runner_kind == "subprocess_real"
    assert decision.stage_execution == {"build": "execute", "flash": "await_approval", "verify": "dry_run"}


def test_runner_policy_marks_verify_as_pending_approval_when_requested_without_stage_approval() -> None:
    decision = RunnerPolicy().decide(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="recording",
    )

    assert decision.policy_action == "execute_real_verify"
    assert decision.runner_kind == "recording"
    assert decision.stage_execution == {"build": "execute", "flash": "execute", "verify": "await_approval"}


def test_runner_policy_marks_verify_as_execute_for_subprocess_real_backend() -> None:
    decision = RunnerPolicy().decide(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="subprocess_real",
    )

    assert decision.policy_action == "execute_loop"
    assert decision.runner_kind == "subprocess_real"
    assert decision.stage_execution == {"build": "execute", "flash": "execute", "verify": "execute"}


def test_runner_policy_awaits_verify_approval_for_subprocess_real_backend() -> None:
    decision = RunnerPolicy().decide(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
    )

    assert decision.policy_action == "execute_real_verify"
    assert decision.runner_kind == "subprocess_real"
    assert decision.stage_execution == {"build": "execute", "flash": "execute", "verify": "await_approval"}


def test_runner_factory_returns_command_runner_for_subprocess_backend() -> None:
    runner = RunnerFactory().create(
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        runner_backend="subprocess_real",
    )
    assert isinstance(runner, CommandRunner)
    assert not isinstance(runner, RecordingCommandRunner)
