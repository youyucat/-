from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from embedded_ai_toolchain.cli import app


runner = CliRunner()


def _write_demo_keil_project(project_root: Path) -> None:
    (project_root / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F103RC",
                "Mcu.CPN=STM32F103RCT6",
                "Mcu.Package=LQFP64",
                "ProjectManager.ToolChain=MDK-ARM",
                "RCC.HSE_VALUE=8000000",
                "PA9.Signal=USART1_TX",
                "PA10.Signal=USART1_RX",
            ]
        ),
        encoding="utf-8",
    )
    mdk_root = project_root / "MDK-ARM"
    mdk_root.mkdir()
    (mdk_root / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")


def _contract_payload() -> dict[str, object]:
    return {
        "batch_id": "uart-status-001",
        "goal": "Add UART status reporting",
        "batch_goal": "Implement parser branch",
        "allowed_files": ["App/uart_cmd.c"],
        "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
        "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
        "constraints": ["Do not modify vendor HAL"],
        "risk_level": "medium",
        "stop_conditions": ["If more files are needed, stop and expand contract"],
    }


def _feature_request_payload() -> dict[str, object]:
    return {
        "feature_goal": "Implement a dinosaur jump game on OLED",
        "feature_type": "display_game",
        "acceptance_mode": "serial_pattern",
        "display_controller": "SSD1306",
        "display_bus": "i2c",
        "display_resolution": "128x64",
        "display_pins": {"scl": "PB6", "sda": "PB7"},
        "serial_port": "COM7",
        "serial_expect": "GAME:READY",
        "input_bindings": {
            "jump": {
                "mode": "single",
                "pins": ["PA0"],
                "active_level": "low",
            }
        },
    }


def test_init_command_creates_governance_workspace_and_bridge_files(tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["project_root"] == str(tmp_path)
    assert (tmp_path / ".embedded_ai").exists()
    assert (tmp_path / "AGENTS.md").exists()
    assert (tmp_path / "CLAUDE.md").exists()


def test_inspect_command_persists_context_and_workflow_for_existing_project(tmp_path: Path) -> None:
    _write_demo_keil_project(tmp_path)

    result = runner.invoke(app, ["inspect", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["bootstrap"]["classification"] == "ready"
    context_path = tmp_path / ".embedded_ai" / "context" / "current.json"
    workflow_path = tmp_path / ".embedded_ai" / "workflow" / "current.json"
    assert context_path.exists()
    assert workflow_path.exists()
    context_payload = json.loads(context_path.read_text(encoding="utf-8"))
    assert context_payload["confirmed_facts"]["project_family"] == "cubemx_keil"


def test_feature_intake_command_persists_feature_context(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request.json"
    request_file.write_text(json.dumps(_feature_request_payload()), encoding="utf-8")

    result = runner.invoke(app, ["feature-intake", str(tmp_path), "--file", str(request_file)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["feature_intake"]["can_proceed"] is True
    feature_context_path = tmp_path / ".embedded_ai" / "context" / "feature-current.json"
    assert feature_context_path.exists()
    feature_payload = json.loads(feature_context_path.read_text(encoding="utf-8"))
    assert feature_payload["confirmed_facts"]["feature_type"] == "display_game"


def test_feature_intake_interactive_resolves_missing_display_game_facts(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request_incomplete.json"
    request_file.write_text(
        json.dumps(
            {
                "feature_goal": "Implement a dinosaur jump game on OLED",
                "feature_type": "display_game",
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        ["feature-intake", str(tmp_path), "--file", str(request_file), "--interactive"],
        input="SSD1306\ni2c\n128x64\nPB6\nPB7\nsingle\nPA0\nlow\nserial_pattern\nCOM7\nGAME:READY\n",
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["feature_intake"]["can_proceed"] is True
    feature_context_path = tmp_path / ".embedded_ai" / "context" / "feature-current.json"
    feature_payload = json.loads(feature_context_path.read_text(encoding="utf-8"))
    assert feature_payload["confirmed_facts"]["display_controller"] == "SSD1306"
    assert feature_payload["confirmed_facts"]["display_bus"] == "i2c"
    assert feature_payload["confirmed_facts"]["display_pins"]["scl"] == "PB6"
    assert feature_payload["confirmed_facts"]["input_bindings"]["jump"]["pins"] == ["PA0"]
    assert feature_payload["confirmed_facts"]["input_bindings"]["jump"]["active_level"] == "low"
    assert feature_payload["confirmed_facts"]["serial_expect"] == "GAME:READY"


def test_contract_command_blocks_when_feature_intake_is_missing(tmp_path: Path) -> None:
    contract_file = tmp_path / "contract.json"
    contract_file.write_text(json.dumps(_contract_payload()), encoding="utf-8")

    result = runner.invoke(app, ["contract", str(tmp_path), "--file", str(contract_file)])

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["next_action"] == "run_feature_intake"
    assert payload["blocking_reason"] == "feature_intake_missing"


def test_run_command_blocks_when_feature_intake_is_blocked(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request_incomplete.json"
    request_file.write_text(
        json.dumps(
            {
                "feature_goal": "Implement a dinosaur jump game on OLED",
                "feature_type": "display_game",
            }
        ),
        encoding="utf-8",
    )
    blocked_result = runner.invoke(app, ["feature-intake", str(tmp_path), "--file", str(request_file)])
    assert blocked_result.exit_code == 0

    contract_file = tmp_path / "contract.json"
    contract_file.write_text(json.dumps(_contract_payload()), encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            str(tmp_path),
            "--adapter-mode",
            "mock",
            "--contract-file",
            str(contract_file),
            "--target-id",
            "blocked-board",
        ],
    )

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["blocking_reason"] == "feature_intake_blocked"
    assert payload["next_action"] == "resolve_unknowns"


def test_contract_command_persists_contract_artifact(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request.json"
    request_file.write_text(json.dumps(_feature_request_payload()), encoding="utf-8")
    feature_result = runner.invoke(app, ["feature-intake", str(tmp_path), "--file", str(request_file)])
    assert feature_result.exit_code == 0

    contract_file = tmp_path / "contract.json"
    contract_file.write_text(json.dumps(_contract_payload()), encoding="utf-8")

    result = runner.invoke(app, ["contract", str(tmp_path), "--file", str(contract_file)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    artifact_path = Path(payload["artifact_path"])
    assert artifact_path == tmp_path / ".embedded_ai" / "contracts" / "uart-status-001.json"
    assert artifact_path.exists()


def test_run_command_executes_mock_loop_and_mirrors_report(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request.json"
    request_file.write_text(json.dumps(_feature_request_payload()), encoding="utf-8")
    feature_result = runner.invoke(app, ["feature-intake", str(tmp_path), "--file", str(request_file)])
    assert feature_result.exit_code == 0

    contract_file = tmp_path / "contract.json"
    contract_file.write_text(json.dumps(_contract_payload()), encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            str(tmp_path),
            "--adapter-mode",
            "mock",
            "--contract-file",
            str(contract_file),
            "--target-id",
            "board-a",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["run"]["final_state"] == "terminate"
    report_path = Path(payload["report_path"])
    assert report_path.exists()
    assert report_path.parent == tmp_path / ".embedded_ai" / "reports"


def test_doctor_command_reports_structured_readiness_for_project(tmp_path: Path, monkeypatch) -> None:
    _write_demo_keil_project(tmp_path)

    def fake_which(name: str) -> str | None:
        mapping = {
            "openocd": "C:/tools/openocd.exe",
            "openocd.exe": "C:/tools/openocd.exe",
            "JLinkExe": "C:/tools/JLink.exe",
            "JLink.exe": "C:/tools/JLink.exe",
        }
        return mapping.get(name)

    monkeypatch.setattr("embedded_ai_toolchain.cli.shutil.which", fake_which)

    result = runner.invoke(app, ["doctor", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["project"]["classification"] == "ready"
    assert payload["tooling"]["openocd"]["found"] is True
    assert payload["tooling"]["jlink"]["found"] is True
    assert payload["project"]["support_tier"] == "formal"
    assert payload["project"]["formal_target"] == "stm32f1_baremetal"
    assert payload["project"]["release_gate"]["release_ready"] is False
    assert "real hardware matrix incomplete" in payload["project"]["release_gate"]["reasons"]


def test_doctor_command_marks_unsupported_project_as_manual_only(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("no embedded project here", encoding="utf-8")

    result = runner.invoke(app, ["doctor", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["project"]["classification"] == "no_project_detected"
    assert payload["project"]["support_tier"] == "manual-only"
    assert payload["project"]["formal_target"] is None


def test_hardware_acceptance_command_persists_matrix_and_unblocks_release_gate(tmp_path: Path) -> None:
    matrix_file = tmp_path / "hardware_matrix.json"
    matrix_file.write_text(
        json.dumps(
            {
                "hardware_results": {
                    "stm32f1_baremetal": True,
                    "stm32f4_baremetal": True,
                    "stm32f4_freertos": True,
                    "stm32h7_freertos": True,
                },
                "updated_by": "tester",
                "notes": ["full matrix complete"],
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["hardware-acceptance", str(tmp_path), "--file", str(matrix_file)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["release_gate"]["release_ready"] is True
    artifact_path = Path(payload["artifact_path"])
    assert artifact_path == tmp_path / ".embedded_ai" / "reports" / "hardware_acceptance_matrix.json"
    assert artifact_path.exists()


def test_hardware_acceptance_from_report_command_updates_matrix_from_successful_real_report(tmp_path: Path) -> None:
    _write_demo_keil_project(tmp_path)
    report_file = tmp_path / "report.json"
    report_file.write_text(
        json.dumps(
            {
                "final_state": "terminate",
                "execution_plan": {"adapter_mode": "real", "execution_mode": "execute"},
                "stage_execution": {"build": "execute", "flash": "execute", "verify": "execute"},
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        ["hardware-acceptance-from-report", str(tmp_path), "--report-file", str(report_file), "--updated-by", "tester"],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["updated"] is True
    assert payload["formal_target"] == "stm32f1_baremetal"


def test_run_command_real_mode_returns_hardware_acceptance_closure_status(tmp_path: Path, monkeypatch) -> None:
    _write_demo_keil_project(tmp_path)
    (tmp_path / "firmware.elf").write_text("elf", encoding="utf-8")
    runtime_inputs_file = tmp_path / "runtime_inputs.json"
    runtime_inputs_file.write_text(
        json.dumps(
            {
                "makefile": "MDK-ARM/demo.uvprojx",
                "firmware_elf": "firmware.elf",
                "board_cfg": "board.cfg",
                "serial_port": "COM4",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
            }
        ),
        encoding="utf-8",
    )

    def fake_which(name: str) -> str | None:
        mapping = {
            "make": "C:/tools/make.exe",
            "arm-none-eabi-gcc": "C:/tools/arm-none-eabi-gcc.exe",
            "openocd": "C:/tools/openocd.exe",
            "openocd.exe": "C:/tools/openocd.exe",
        }
        return mapping.get(name)

    monkeypatch.setattr("embedded_ai_toolchain.cli.shutil.which", fake_which)
    monkeypatch.setattr("embedded_ai_toolchain.bootstrap.variant_execution_service.shutil.which", fake_which)

    result = runner.invoke(
        app,
        [
            "run",
            str(tmp_path),
            "--adapter-mode",
            "real",
            "--runtime-inputs-file",
            str(runtime_inputs_file),
            "--target-id",
            "board-a",
            "--execution-mode",
            "execute",
            "--approval-granted",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["run"]["hardware_acceptance"]["updated"] is True
    assert payload["run"]["hardware_acceptance"]["formal_target"] == "stm32f1_baremetal"
    assert payload["run"]["closure_status"]["status"] == "closed"
    assert payload["run"]["closure_status"]["stage"] == "complete"


def test_feature_acceptance_command_records_manual_observation_and_updates_workflow(tmp_path: Path) -> None:
    request_file = tmp_path / "feature_request.json"
    request_file.write_text(json.dumps(_feature_request_payload()), encoding="utf-8")
    feature_result = runner.invoke(app, ["feature-intake", str(tmp_path), "--file", str(request_file)])
    assert feature_result.exit_code == 0

    acceptance_file = tmp_path / "feature_acceptance.json"
    acceptance_file.write_text(
        json.dumps(
            {
                "passed": True,
                "updated_by": "tester",
                "summary": "Observed OLED game running on board.",
                "observations": ["render ok", "input ok"],
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["feature-acceptance", str(tmp_path), "--file", str(acceptance_file)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["passed"] is True
    assert payload["closure_status"]["status"] == "closed"
    assert payload["closure_status"]["stage"] == "complete"
    workflow_path = tmp_path / ".embedded_ai" / "workflow" / "current.json"
    workflow_payload = json.loads(workflow_path.read_text(encoding="utf-8"))
    assert workflow_payload["stage"] == "feature-acceptance"
    assert workflow_payload["acceptance_mode"] == "serial_pattern"
