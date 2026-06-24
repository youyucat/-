from pathlib import Path
import json
import subprocess

import pytest
from embedded_ai_toolchain.adapters.command_runner import RecordingCommandRunner
from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.agent_api.diagnosis_api import run_diagnosis
from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.agent_api.oracle_api import run_oracle
from embedded_ai_toolchain.agent_api.repair_api import run_repair
from embedded_ai_toolchain.agent_api.variant_execution_api import plan_variant_execution
import embedded_ai_toolchain.bootstrap.variant_execution_service as planner_module
from embedded_ai_toolchain.contracts.diagnosis import DiagnosisRequest
from embedded_ai_toolchain.contracts.intake import IntakeRequest
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.contracts.oracle import OracleRequest
from embedded_ai_toolchain.contracts.repair import RepairRequest
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionRequest


def test_run_intake_returns_structured_unknowns_and_cold_start(tmp_path: Path) -> None:
    request = IntakeRequest(
        project_name="demo",
        project_root=tmp_path,
        chip_name="STM32F103C8T6",
        package="LQFP48",
        flash_kb=64,
        ram_kb=20,
        debug_interface="swd",
        clock_source="hse",
        pin_map={"uart1_tx": "PA9", "uart1_rx": "PA10"},
        toolchain_name="arm-gcc",
        verification_mode="serial+tcp",
        governance_mode="checkpoint",
        auto_repair_scope=["build_config"],
        unknowns=[],
        baseline_path=None,
    )

    result = run_intake(request)

    assert result.can_proceed is True
    assert result.cold_start is True
    assert result.blocking_unknown_keys == []
    assert result.next_action == "proceed_to_loop"
    assert result.normalized_project_profile.project_name == "demo"
    assert result.normalized_target_manifest.chip_name == "STM32F103C8T6"


def test_run_loop_returns_structured_result_with_next_action_and_run_record(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.requires_approval is False
    assert result.next_action == "complete"
    assert result.run_record_path is not None
    assert result.run_record_path.exists()


def test_run_loop_records_change_contract_metadata_when_provided(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        change_contract={
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_intent_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        },
    )

    result = run_loop(request)

    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["change_contract"]["batch_id"] == "uart-status-001"
    assert payload["change_contract"]["acceptance_target"]["type"] == "serial_pattern"


def test_run_loop_preflight_block_still_records_change_contract_metadata(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        flash_backend="openocd",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        change_contract={
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c"],
            "change_intent_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
            },
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        },
    )

    result = run_loop(request)

    assert result.final_state == "blocked"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["change_contract"]["batch_id"] == "uart-status-001"


def test_run_loop_mirrors_run_record_into_governance_workspace_reports(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        change_contract={
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c"],
            "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        },
    )

    result = run_loop(request)

    assert result.run_record_path is not None
    mirrored_reports = list((tmp_path / ".embedded_ai" / "reports").glob("*.json"))
    assert len(mirrored_reports) == 1


def test_run_loop_blocks_when_change_contract_and_generation_metadata_disagree(tmp_path: Path) -> None:
    from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
    from embedded_ai_toolchain.generation.service import GenerationService
    from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
    from embedded_ai_toolchain.runtime.lock_store import FileLockStore
    from embedded_ai_toolchain.runtime.run_record import RunRecordWriter

    class MismatchedGenerationService(GenerationService):
        def generate(self, **kwargs):
            return super().generate(
                feature_goal="Wrong Goal",
                batch_goal="Wrong Batch",
                allowed_files=["Other/file.c"],
                acceptance_target={"type": "serial_pattern", "expect": "WRONG"},
            )

    executor = LoopExecutor(
        MockAdapterBundle(success=True),
        run_record_writer=RunRecordWriter(tmp_path / "records"),
        lock_store=FileLockStore(tmp_path / "locks"),
        governance_mode="full_auto",
        change_contract={
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c"],
            "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        },
    )
    executor.generation_service = MismatchedGenerationService()

    result = executor.run(target_id="board-a")

    assert result.final_state == "blocked"
    assert result.next_action == "resolve_review_findings"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert "generated file scope does not match change contract" in payload["review"]["must_fix"]


def test_run_loop_supports_real_adapter_mode_with_dry_run_command_trace(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F103RC",
                "Mcu.CPN=STM32F103RCT6",
                "ProjectManager.ToolChain=MDK-ARM",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "MDK-ARM").mkdir()
    (tmp_path / "MDK-ARM" / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.hardware_acceptance is not None
    assert result.hardware_acceptance["updated"] is False
    assert result.hardware_acceptance["reason"] == "report_not_real_execute_success"
    assert result.closure_status is not None
    assert result.closure_status["status"] == "open"
    assert result.closure_status["stage"] == "hardware_acceptance"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["hardware_acceptance"]["updated"] is False
    assert payload["closure_status"]["status"] == "open"
    timeline = payload["timeline"]
    assert len(timeline) == 4
    assert timeline[0] == {"state": "review", "ok": True, "detail": "review ok"}
    assert timeline[1] == {"state": "build", "ok": True, "detail": "dry-run: make -f Makefile"}
    assert timeline[2] == {"state": "flash", "ok": True, "detail": "dry-run: openocd -f board.cfg -c program firmware.elf verify reset exit"}
    assert timeline[3]["state"] == "verify" and timeline[3]["ok"] is True


def test_run_loop_records_effective_arm_gcc_backend_for_uvprojx_without_explicit_keil(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        makefile="MDK-ARM/demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["execution_plan"]["build_backend"] == "arm-gcc"
    assert payload["execution_plan"]["commands"]["build"] == ["make", "-f", "MDK-ARM/demo.uvprojx"]
    assert payload["timeline"][1] == {"state": "build", "ok": True, "detail": "dry-run: make -f MDK-ARM/demo.uvprojx"}


def test_run_loop_real_mode_requires_complete_tool_arguments(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=None,
    )

    with pytest.raises(ValueError, match="tcp_port"):
        run_loop(request)


def test_run_loop_rejects_unknown_build_backend(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        build_backend="bazel",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    with pytest.raises(ValueError, match="Unsupported build_backend"):
        run_loop(request)


def test_run_loop_real_mode_allows_jlink_without_board_cfg(tmp_path: Path) -> None:
    elf = tmp_path / "firmware.elf"
    elf.write_bytes(b"\x7fELF")
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        flash_backend="jlink",
        makefile="Makefile",
        board_cfg=None,
        firmware_elf=str(elf),
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    timeline = payload["timeline"]
    assert len(timeline) == 4
    assert timeline[0] == {"state": "review", "ok": True, "detail": "review ok"}
    assert timeline[1] == {"state": "build", "ok": True, "detail": "dry-run: make -f Makefile"}
    assert timeline[2]["state"] == "flash" and timeline[2]["ok"] is True
    assert "JLinkExe -CommandFile" in timeline[2]["detail"]
    assert timeline[3]["state"] == "verify" and timeline[3]["ok"] is True


def test_run_loop_real_mode_allows_stlink_without_board_cfg(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="dry_run",
        flash_backend="stlink",
        makefile="Makefile",
        board_cfg=None,
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    timeline = payload["timeline"]
    assert len(timeline) == 4
    assert timeline[0] == {"state": "review", "ok": True, "detail": "review ok"}
    assert timeline[1] == {"state": "build", "ok": True, "detail": "dry-run: make -f Makefile"}
    assert timeline[2] == {"state": "flash", "ok": True, "detail": "dry-run: st-flash --reset write firmware.elf 0x08000000"}
    assert timeline[3]["state"] == "verify" and timeline[3]["ok"] is True


def test_run_loop_checkpoint_governance_requires_approval(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="checkpoint",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
    )

    result = run_loop(request)

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert result.next_action == "await_user_approval"


def test_run_loop_checkpoint_governance_executes_after_explicit_approval(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="checkpoint",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        approval_granted=True,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.requires_approval is False


def test_run_loop_real_execute_mode_requires_approval_even_in_full_auto(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert result.next_action == "await_user_approval"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    plan = payload["execution_plan"]
    assert plan["adapter_mode"] == "real"
    assert plan["commands"]["build"] == ["make", "-f", "Makefile"]
    assert plan["commands"]["flash"] == ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"]
    assert "embedded_ai_toolchain.tools.serial_capture" in " ".join(plan["commands"]["verify_serial"])
    assert "embedded_ai_toolchain.tools.tcp_verify" in " ".join(plan["commands"]["verify_tcp"])


def test_run_loop_real_execute_mode_runs_recording_runner_after_approval(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F103RC",
                "Mcu.CPN=STM32F103RCT6",
                "ProjectManager.ToolChain=MDK-ARM",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "MDK-ARM").mkdir()
    (tmp_path / "MDK-ARM" / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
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

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.hardware_acceptance is not None
    assert result.hardware_acceptance["updated"] is True
    assert result.closure_status is not None
    assert result.closure_status["status"] == "closed"
    assert result.closure_status["stage"] == "complete"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["hardware_acceptance"]["updated"] is True
    assert payload["closure_status"]["status"] == "closed"
    trace = payload["execution_trace"]
    assert len(trace) == 4
    assert trace[0] == {"stage": "build", "command": ["make", "-f", "Makefile"], "returncode": 0}
    assert trace[1] == {"stage": "flash", "command": ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"], "returncode": 0}
    assert trace[2]["stage"] == "verify_serial" and trace[2]["returncode"] == 0
    assert "embedded_ai_toolchain.tools.serial_capture" in " ".join(trace[2]["command"])
    assert trace[3]["stage"] == "verify_tcp" and trace[3]["returncode"] == 0
    assert "embedded_ai_toolchain.tools.tcp_verify" in " ".join(trace[3]["command"])
    hardware_matrix = json.loads((tmp_path / ".embedded_ai" / "reports" / "hardware_acceptance_matrix.json").read_text(encoding="utf-8"))
    assert hardware_matrix["hardware_results"]["stm32f1_baremetal"] is True
    assert hardware_matrix["evidence_sources"][0]["type"] == "run_report"


def test_run_loop_subprocess_backend_executes_build_only_and_keeps_flash_verify_dry_run(
    tmp_path: Path,
    monkeypatch,
) -> None:
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F103RC",
                "Mcu.CPN=STM32F103RCT6",
                "ProjectManager.ToolChain=MDK-ARM",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "MDK-ARM").mkdir()
    (tmp_path / "MDK-ARM" / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")
    calls: list[list[str]] = []

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build"],
        stage_approvals={"build": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert calls == [["make", "-f", "Makefile"]]
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["execution_trace"] == [
        {"stage": "build", "command": ["make", "-f", "Makefile"], "returncode": 0},
    ]
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "dry_run",
        "verify": "dry_run",
    }
    timeline = payload["timeline"]
    assert len(timeline) == 4
    assert timeline[0] == {"state": "review", "ok": True, "detail": "review ok"}
    assert timeline[1] == {"state": "build", "ok": True, "detail": "execute: make -f Makefile"}
    assert timeline[2] == {"state": "flash", "ok": True, "detail": "dry-run: openocd -f board.cfg -c program firmware.elf verify reset exit"}
    assert timeline[3]["state"] == "verify" and timeline[3]["ok"] is True
    assert not (tmp_path / ".embedded_ai" / "reports" / "hardware_acceptance_matrix.json").exists()


def test_run_loop_subprocess_build_failure_sets_failed_state_and_records_error_summary(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 2, stdout="", stderr="make: missing target")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "failed"
    assert result.next_action == "inspect_build_failure"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["timeline"] == [
        {"state": "review", "ok": True, "detail": "review ok"},
        {"state": "build", "ok": False, "detail": "execute: make -f Makefile"},
    ]
    assert payload["build_error"] == {
        "command": ["make", "-f", "Makefile"],
        "returncode": 2,
        "stdout": "",
        "stderr": "make: missing target",
    }


def test_run_loop_subprocess_backend_uses_custom_make_executable(
    tmp_path: Path,
    monkeypatch,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build"],
        stage_approvals={"build": True},
        runner_backend="subprocess_real",
        make_executable=r"C:\tools\make.exe",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert calls == [[r"C:\tools\make.exe", "-f", "Makefile"]]


def test_plan_variant_execution_hands_off_explicit_keil_build_backend_into_run_loop(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    fake_uv4 = tmp_path / "UV4.exe"
    fake_uv4.write_text("fake")
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
                "serial_expect": "BOOT:OK",
                "tcp_expect": "HEARTBEAT:OK",
            }
        ),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "variant_manifest.json").write_text(
        json.dumps(
            {
                "source_project": str(tmp_path / "source"),
                "project_family": "cubemx_keil",
                "chip_name": "STM32F103RC",
                "backend": "keil_openocd",
                "mutation_policy": "read_only_source",
                "bootstrap_mode": "derive_from_detected_project",
            }
        ),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "execution_plan.json").write_text(
        json.dumps(
            {
                "build_backend": "keil-mdk",
                "uvprojx": "MDK-ARM/OV_Watch.uvprojx",
                "firmware_hex": "MDK-ARM/output/OV_Watch_NoBoot.hex",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
                "serial_expect": "BOOT:OK",
                "tcp_expect": "HEARTBEAT:OK",
            }
        ),
        encoding="utf-8",
    )

    original_which = planner_module.shutil.which

    def fake_locator(tool_name: str) -> str | None:
        if tool_name == "openocd":
            return f"C:/tools/{tool_name}.exe"
        return original_which(tool_name)

    planner_module.shutil.which = fake_locator
    try:
        plan = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
                runtime_inputs={
                    "serial_port": "COM4",
                    "uv4_executable": str(fake_uv4),
                },
            )
        )
    finally:
        planner_module.shutil.which = original_which

    assert plan.can_execute is True
    assert plan.loop_request is not None
    assert plan.loop_request.build_backend == "keil-mdk"

    result = run_loop(plan.loop_request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    project_path = str(variant_root / "MDK-ARM" / "OV_Watch.uvprojx").replace("\\", "/")
    assert payload["execution_plan"]["build_backend"] == "keil-mdk"
    assert payload["execution_plan"]["commands"]["build"] == [str(fake_uv4), "-b", project_path]
    assert payload["timeline"][1] == {
        "state": "build",
        "ok": True,
        "detail": f"dry-run: {fake_uv4} -b {project_path}",
    }


def test_run_loop_subprocess_backend_requests_separate_flash_approval_when_flash_is_requested(
    tmp_path: Path,
    monkeypatch,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert result.next_action == "await_user_approval"
    assert calls == []
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "await_approval",
        "verify": "dry_run",
    }
    assert payload["execution_plan"]["requested_real_stages"] == ["build", "flash"]
    assert payload["execution_plan"]["stage_approvals"] == {"build": True}


def test_run_loop_subprocess_backend_executes_flash_after_separate_flash_approval(
    tmp_path: Path,
    monkeypatch,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert calls == [
        ["make", "-f", "Makefile"],
        ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"],
    ]
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["execution_trace"] == [
        {"stage": "build", "command": ["make", "-f", "Makefile"], "returncode": 0},
        {"stage": "flash", "command": ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"], "returncode": 0},
    ]
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "execute",
        "verify": "dry_run",
    }
    timeline = payload["timeline"]
    assert len(timeline) == 4
    assert timeline[0] == {"state": "review", "ok": True, "detail": "review ok"}
    assert timeline[1] == {"state": "build", "ok": True, "detail": "execute: make -f Makefile"}
    assert timeline[2] == {"state": "flash", "ok": True, "detail": "execute: openocd -f board.cfg -c program firmware.elf verify reset exit"}
    assert timeline[3]["state"] == "verify" and timeline[3]["ok"] is True


def test_run_loop_subprocess_flash_failure_sets_failed_state_and_records_flash_error_summary(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        if command[0] == "make":
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
        return subprocess.CompletedProcess(command, 3, stdout="", stderr="openocd: target not halted")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "failed"
    assert result.next_action == "fix_flash_link_and_rerun"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["timeline"] == [
        {"state": "review", "ok": True, "detail": "review ok"},
        {"state": "build", "ok": True, "detail": "execute: make -f Makefile"},
        {"state": "flash", "ok": False, "detail": "execute: openocd -f board.cfg -c program firmware.elf verify reset exit"},
    ]
    assert payload["flash_error"] == {
        "command": ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"],
        "returncode": 3,
        "stdout": "",
        "stderr": "openocd: target not halted",
    }
    assert payload["recovery"]["incident"] == "flash_link_error"
    assert payload["recovery"]["user_action_required"] is True


def test_run_loop_recording_backend_requests_separate_verify_approval_when_verify_is_requested(
    tmp_path: Path,
) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="recording",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert result.next_action == "await_user_approval"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "execute",
        "verify": "await_approval",
    }
    assert payload["execution_plan"]["requested_real_stages"] == ["build", "flash", "verify"]
    assert payload["execution_plan"]["stage_approvals"] == {"build": True, "flash": True}


def test_run_loop_recording_backend_executes_verify_after_verify_approval(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="recording",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "execute",
        "verify": "execute",
    }
    trace = payload["execution_trace"]
    assert len(trace) == 4
    assert trace[0] == {"stage": "build", "command": ["make", "-f", "Makefile"], "returncode": 0}
    assert trace[1] == {"stage": "flash", "command": ["openocd", "-f", "board.cfg", "-c", "program firmware.elf verify reset exit"], "returncode": 0}
    assert trace[2]["stage"] == "verify_serial" and trace[2]["returncode"] == 0
    assert "embedded_ai_toolchain.tools.serial_capture" in " ".join(trace[2]["command"])
    assert trace[3]["stage"] == "verify_tcp" and trace[3]["returncode"] == 0
    assert "embedded_ai_toolchain.tools.tcp_verify" in " ".join(trace[3]["command"])


def test_run_loop_recording_backend_verify_failure_records_verify_error(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_record(self, command: list[str]) -> subprocess.CompletedProcess[str]:
        if "tcp_verify" in " ".join(command):
            return subprocess.CompletedProcess(command, 7, stdout="", stderr="tcp: timeout")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(RecordingCommandRunner, "_record", fake_record)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="recording",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "diagnose"
    assert result.next_action == "inspect_diagnosis"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    verify_err = payload["verify_error"]
    assert verify_err["serial"]["returncode"] == 0
    assert "embedded_ai_toolchain.tools.serial_capture" in " ".join(verify_err["serial"]["command"])
    assert verify_err["tcp"]["returncode"] == 7
    assert "embedded_ai_toolchain.tools.tcp_verify" in " ".join(verify_err["tcp"]["command"])


def test_run_loop_subprocess_flash_failure_returns_hardware_fix_next_action(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        if command[0] == "make":
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
        return subprocess.CompletedProcess(command, 3, stdout="", stderr="openocd: target not halted")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "failed"
    assert result.next_action == "fix_flash_link_and_rerun"
    assert result.recovery is not None
    assert result.recovery["incident"] == "flash_link_error"
    assert result.recovery["user_action_required"] is True


def test_run_loop_subprocess_serial_only_no_data_returns_hardware_fix_next_action(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool) -> subprocess.CompletedProcess[str]:
        joined = " ".join(command)
        if command[0] == "make":
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
        if command[0] == "openocd":
            return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")
        if "embedded_ai_toolchain.tools.serial_capture" in joined:
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="pattern not found: GAME:READY")
        raise AssertionError(f"unexpected command: {command}")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM7",
        serial_baudrate=115200,
        serial_expect="GAME:READY",
        tcp_host="",
        tcp_port=0,
    )

    result = run_loop(request)

    assert result.final_state == "diagnose"
    assert result.next_action == "check_board_power_and_uart_output_then_rerun"
    assert result.recovery is not None
    assert result.recovery["incident"] == "serial_output_absent"
    assert result.recovery["user_action_required"] is True


def test_run_loop_records_serial_request_in_verify_command_plan_and_trace(tmp_path: Path) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="recording",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        serial_request="OV",
        serial_expect="OK",
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    serial_command = payload["execution_plan"]["commands"]["verify_serial"]
    assert "--request" in serial_command
    assert "OV" in serial_command
    trace = payload["execution_trace"]
    assert trace[2]["stage"] == "verify_serial"
    assert "--request" in trace[2]["command"]
    assert "OV" in trace[2]["command"]


def test_run_loop_subprocess_backend_fails_when_tools_missing(
    tmp_path: Path,
) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "failed"
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "execute",
        "verify": "execute",
    }
    assert payload["build_error"] is not None
    assert payload["build_error"]["returncode"] == -1


def test_run_loop_subprocess_backend_awaits_verify_approval_without_verify_stage_approval(
    tmp_path: Path,
) -> None:
    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM3",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))
    assert payload["stage_execution"] == {
        "build": "execute",
        "flash": "execute",
        "verify": "await_approval",
    }


def test_run_loop_subprocess_backend_supports_serial_only_verify_without_tcp_execution(
    tmp_path: Path,
    monkeypatch,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash", "verify"],
        stage_approvals={"build": True, "flash": True, "verify": True},
        runner_backend="subprocess_real",
        build_backend="keil-mdk",
        makefile="demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf="firmware.hex",
        serial_port="COM7",
        serial_baudrate=115200,
        serial_expect="this is log task",
        tcp_host="",
        tcp_port=0,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert len(calls) == 3
    assert calls[0][:2] == ["UV4.exe", "-b"]
    assert calls[1][0] == "openocd"
    assert "embedded_ai_toolchain.tools.serial_capture" in calls[2]
    assert all("embedded_ai_toolchain.tools.tcp_verify" not in command for command in calls)


def test_run_loop_subprocess_backend_skips_keil_build_when_existing_hex_is_provided(
    tmp_path: Path,
    monkeypatch,
) -> None:
    calls: list[list[str]] = []
    firmware = tmp_path / "firmware.hex"
    firmware.write_text("hex", encoding="utf-8")

    def fake_run(command: list[str], check: bool, text: bool, capture_output: bool):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    request = LoopRequest(
        success=True,
        cold_start=False,
        target_id="board-a",
        governance_mode="full_auto",
        records_dir=tmp_path / "records",
        locks_dir=tmp_path / "locks",
        adapter_mode="real",
        execution_mode="execute",
        approval_granted=True,
        requested_real_stages=["build", "flash"],
        stage_approvals={"build": True, "flash": True},
        runner_backend="subprocess_real",
        build_backend="keil-mdk",
        makefile="demo.uvprojx",
        board_cfg="board.cfg",
        firmware_elf=str(firmware),
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
    )

    result = run_loop(request)

    assert result.final_state == "terminate"
    assert len(calls) == 1
    assert calls[0][0] == "openocd"


def test_run_oracle_returns_structured_reconfirmation_decision() -> None:
    request = OracleRequest(
        require_approval=True,
        changed=True,
    )

    result = run_oracle(request)

    assert result.may_update is True
    assert result.requires_baseline_reconfirmation is True
    assert result.oracle_governance.model_dump() == {
        "changed": True,
        "requires_approval": True,
        "requires_baseline_reconfirmation": True,
    }
    assert result.next_action == "reconfirm_baseline"
    assert "baseline" in result.summary


def test_run_diagnosis_returns_structured_root_cause_summary() -> None:
    request = DiagnosisRequest(
        timeline=[
            {"state": "review", "ok": True, "detail": "review ok"},
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "tcp timeout"},
        ],
        verify_detail="tcp timeout",
    )

    result = run_diagnosis(request)

    assert result.ok is True
    assert result.category == "verification"
    assert result.next_action == "proceed_to_repair"
    assert "tcp timeout" in result.summary
    assert "prior stages ok" in result.summary


def test_run_repair_preserves_acceptance_contract_in_patch_plan() -> None:
    request = RepairRequest(
        diagnosis_category="verification",
        diagnosis_summary="root cause isolated",
        diagnosis_source_detail="tcp timeout",
        repair_cycle_count=0,
        max_repair_cycles=1,
        allowed_scope=["build_config"],
        acceptance_contract={
            "type": "serial_pattern",
            "expect": "GAME:READY",
        },
    )

    result = run_repair(request)

    assert result.patch_plan.acceptance_contract == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }


def test_run_diagnosis_marks_verification_script_failures_as_non_repairable() -> None:
    request = DiagnosisRequest(
        timeline=[
            {"state": "review", "ok": True, "detail": "review ok"},
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "python verify.py crashed"},
        ],
        verify_detail="python verify.py crashed",
    )

    result = run_diagnosis(request)

    assert result.pipeline_stage == "verify"
    assert result.technical_category == "verification_script"
    assert result.auto_repair_allowed is False


def test_run_diagnosis_marks_serial_port_busy_as_non_repairable() -> None:
    request = DiagnosisRequest(
        timeline=[
            {"state": "review", "ok": True, "detail": "review ok"},
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)"},
        ],
        verify_detail="failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)",
    )

    result = run_diagnosis(request)

    assert result.pipeline_stage == "verify"
    assert result.technical_category == "serial_port_busy"
    assert result.auto_repair_allowed is False
    assert result.next_action == "fix_serial_port_conflict_and_rerun"


def test_run_diagnosis_marks_serial_pattern_mismatch_as_repairable() -> None:
    request = DiagnosisRequest(
        timeline=[
            {"state": "review", "ok": True, "detail": "review ok"},
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "pattern not found: this is log task"},
        ],
        verify_detail="pattern not found: this is log task",
    )

    result = run_diagnosis(request)

    assert result.pipeline_stage == "verify"
    assert result.technical_category == "serial_pattern_mismatch"
    assert result.auto_repair_allowed is True


def test_run_repair_returns_structured_scope_and_budget_decision() -> None:
    request = RepairRequest(
        diagnosis_category="verification",
        diagnosis_summary="root cause isolated",
        diagnosis_source_detail="tcp timeout",
        repair_cycle_count=0,
        max_repair_cycles=1,
        allowed_scope=["build_config"],
    )

    result = run_repair(request)

    assert result.ok is True
    assert result.applied_scope == ["build_config"]
    assert result.patch_plan.allowed_scope == ["build_config"]
    assert result.next_action == "return_to_review"
    assert "repair" in result.summary
