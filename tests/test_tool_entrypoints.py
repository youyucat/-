from pathlib import Path

import embedded_ai_toolchain.bootstrap.variant_execution_service as planner_module
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace
from embedded_ai_toolchain.tool_entrypoints import (
    build_generation_packet_tool,
    record_feature_acceptance_tool,
    record_hardware_acceptance_tool,
    record_hardware_acceptance_from_report_tool,
    record_generated_change_tool,
    run_bootstrap_and_intake_and_plan_tool,
    run_change_contract_tool,
    run_diagnosis_tool,
    run_feature_intake_tool,
    run_intake_tool,
    plan_variant_execution_tool,
    run_loop_tool,
    run_oracle_tool,
    run_repair_tool,
)


def test_run_intake_tool_returns_json_safe_payload(tmp_path: Path) -> None:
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

    assert payload["can_proceed"] is True
    assert payload["cold_start"] is True
    assert payload["blocking_unknown_keys"] == []
    assert payload["next_action"] == "proceed_to_loop"
    assert payload["normalized_project_profile"]["project_name"] == "demo"
    assert payload["normalized_target_manifest"]["chip_name"] == "STM32F103C8T6"
    assert payload["phase0"]["project_intake"]["complete"] is True
    assert payload["phase0"]["target_confirmation"]["complete"] is True
    assert payload["phase0"]["constraint_confirmation"]["complete"] is True
    assert payload["phase0"]["baseline_confirmation"]["cold_start"] is True


def test_run_loop_tool_returns_json_safe_payload_with_stringified_path(tmp_path: Path) -> None:
    payload = run_loop_tool(
        {
            "success": True,
            "cold_start": False,
            "target_id": "board-a",
            "governance_mode": "full_auto",
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
        }
    )

    assert payload["final_state"] == "terminate"
    assert payload["next_action"] == "complete"
    assert isinstance(payload["run_record_path"], str)


def test_run_loop_tool_returns_hardware_acceptance_status_for_real_execute(tmp_path: Path) -> None:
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

    payload = run_loop_tool(
        {
            "success": True,
            "cold_start": False,
            "target_id": "board-a",
            "governance_mode": "full_auto",
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
            "adapter_mode": "real",
            "execution_mode": "execute",
            "approval_granted": True,
            "makefile": "Makefile",
            "board_cfg": "board.cfg",
            "firmware_elf": "firmware.elf",
            "serial_port": "COM3",
            "serial_baudrate": 115200,
            "tcp_host": "127.0.0.1",
            "tcp_port": 9000,
        }
    )

    assert payload["hardware_acceptance"]["updated"] is True
    assert payload["hardware_acceptance"]["formal_target"] == "stm32f1_baremetal"
    assert payload["closure_status"]["status"] == "closed"
    assert payload["closure_status"]["stage"] == "complete"


def test_run_loop_tool_accepts_generated_change_artifact_path(tmp_path: Path) -> None:
    generated = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "codex", "model": "gpt-5"},
            "changed_files": ["App/uart_cmd.c"],
            "change_summary_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
        }
    )
    payload = run_loop_tool(
        {
            "success": True,
            "cold_start": False,
            "target_id": "board-a",
            "governance_mode": "full_auto",
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
            "change_contract": {
                "batch_id": "uart-status-001",
                "goal": "Add UART status reporting",
                "batch_goal": "Implement parser branch",
                "allowed_files": ["App/uart_cmd.c"],
                "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
                "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
                "constraints": ["Do not modify vendor HAL"],
                "risk_level": "medium",
                "stop_conditions": ["If more files are needed, stop and expand contract"],
                "inputs": {"chip_family": "stm32f4", "execution_model": "freertos"},
            },
            "generated_change_artifact_path": generated["artifact_path"],
        }
    )

    assert payload["final_state"] == "terminate"


def test_run_loop_tool_accepts_planned_loop_request_payload_from_public_planner(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "openocd").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        '{"verification_mode":"serial+tcp","required_frames":["BOOT:OK","HEARTBEAT:OK"]}',
        encoding="utf-8",
    )
    (variant_root / "manifests" / "execution_plan.json").write_text(
        '{"makefile":"Makefile","firmware_elf":"firmware.elf","board_cfg":"openocd/acceptance.cfg","serial_port":null,"serial_baudrate":115200,"tcp_host":"127.0.0.1","tcp_port":9000,"verification_mode":"serial+tcp"}',
        encoding="utf-8",
    )
    (variant_root / "manifests" / "variant_manifest.json").write_text(
        '{"source_project":"demo","project_family":"cubemx_keil","chip_name":"STM32F103RC","backend":"keil_openocd","mutation_policy":"read_only_source","bootstrap_mode":"derive_from_detected_project"}',
        encoding="utf-8",
    )

    original_which = planner_module.shutil.which

    def fake_locator(tool_name: str) -> str | None:
        if tool_name in {"make", "arm-none-eabi-gcc", "openocd"}:
            return f"C:/tools/{tool_name}.exe"
        return original_which(tool_name)

    planner_module.shutil.which = fake_locator
    try:
        plan_payload = plan_variant_execution_tool(
            {
                "variant_root": str(variant_root),
                "records_dir": str(tmp_path / "records"),
                "locks_dir": str(tmp_path / "locks"),
                "target_id": "board-a",
                "runtime_inputs": {
                    "makefile": "Makefile",
                    "firmware_elf": "firmware.elf",
                    "serial_port": "COM4",
                    "serial_baudrate": 115200,
                    "tcp_host": "127.0.0.1",
                    "tcp_port": 9000,
                },
            }
        )
    finally:
        planner_module.shutil.which = original_which

    payload = run_loop_tool(plan_payload["loop_request"])

    assert payload["final_state"] == "terminate"
    assert payload["next_action"] == "complete"
    assert isinstance(payload["run_record_path"], str)


def test_bootstrap_plan_tool_returns_json_safe_payload(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_and_intake_and_plan_tool(
        {
            "project_root": str(tmp_path),
            "runtime_inputs": {
                "serial_port": "COM4",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
            },
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
            "target_id": "board-a",
        }
    )

    assert payload["bootstrap"]["classification"] == "needs_acceptance_variant"
    assert payload["intake"]["can_proceed"] is True
    assert isinstance(payload["loop_plan"], dict)


def test_run_oracle_tool_returns_json_safe_payload() -> None:
    payload = run_oracle_tool({"require_approval": True, "changed": True})

    assert payload == {
        "may_update": True,
        "requires_baseline_reconfirmation": True,
        "oracle_governance": {
            "changed": True,
            "requires_approval": True,
            "requires_baseline_reconfirmation": True,
        },
        "next_action": "reconfirm_baseline",
        "summary": payload["summary"],
    }


def test_run_diagnosis_tool_returns_json_safe_payload() -> None:
    payload = run_diagnosis_tool(
        {
            "timeline": [
                {"state": "review", "ok": True, "detail": "review ok"},
                {"state": "build", "ok": True, "detail": "build ok"},
                {"state": "flash", "ok": True, "detail": "flash ok"},
                {"state": "verify", "ok": False, "detail": "tcp timeout"},
            ],
            "verify_detail": "tcp timeout",
        }
    )

    assert payload["ok"] is True
    assert payload["category"] == "verification"
    assert payload["next_action"] == "proceed_to_repair"


def test_run_repair_tool_returns_json_safe_payload() -> None:
    payload = run_repair_tool(
        {
            "diagnosis_category": "verification",
            "diagnosis_summary": "root cause isolated",
            "diagnosis_source_detail": "tcp timeout",
            "repair_cycle_count": 0,
            "max_repair_cycles": 1,
            "allowed_scope": ["build_config"],
            "acceptance_contract": {"type": "serial_pattern", "expect": "GAME:READY"},
        }
    )

    assert payload["ok"] is True
    assert payload["applied_scope"] == ["build_config"]
    assert payload["patch_plan"]["allowed_scope"] == ["build_config"]
    assert payload["patch_plan"]["acceptance_contract"] == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }
    assert payload["next_action"] == "return_to_review"


def test_run_change_contract_tool_is_exposed_from_public_tool_entrypoints() -> None:
    payload = run_change_contract_tool(
        {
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
    )

    assert payload["batch_goal"] == "Implement parser branch"


def test_build_generation_packet_tool_can_persist_governance_artifact(tmp_path: Path) -> None:
    app_file = tmp_path / "App" / "uart_cmd.c"
    app_file.parent.mkdir(parents=True)
    app_file.write_text("before\n", encoding="utf-8")
    payload = build_generation_packet_tool(
        {
            "project_root": str(tmp_path),
            "change_contract": {
                "batch_id": "uart-status-001",
                "goal": "Add UART status reporting",
                "batch_goal": "Implement parser branch",
                "allowed_files": ["App/uart_cmd.c"],
                "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
                "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
                "constraints": ["Do not modify vendor HAL"],
                "risk_level": "medium",
                "stop_conditions": ["If more files are needed, stop and expand contract"],
                "inputs": {"chip_family": "stm32f4", "execution_model": "freertos"},
            },
        }
    )

    assert payload["batch_goal"] == "Implement parser branch"
    assert payload["artifact_paths"]["generation_current"].replace("\\", "/").endswith(".embedded_ai/workflow/generation-current.json")
    assert payload["artifact_paths"]["generation_history"].replace("\\", "/").endswith(".embedded_ai/workflow/generation-history/uart-status-001.json")
    assert payload["artifact_paths"]["generation_baseline"].replace("\\", "/").endswith(".embedded_ai/workflow/generation-baselines/uart-status-001.json")


def test_record_generated_change_tool_writes_generated_change_record(tmp_path: Path) -> None:
    app_file = tmp_path / "App" / "uart_cmd.c"
    app_file.parent.mkdir(parents=True)
    app_file.write_text("before\n", encoding="utf-8")
    build_generation_packet_tool(
        {
            "project_root": str(tmp_path),
            "change_contract": {
                "batch_id": "uart-status-001",
                "goal": "Add UART status reporting",
                "batch_goal": "Implement parser branch",
                "allowed_files": ["App/uart_cmd.c"],
                "change_intent_by_file": {"App/uart_cmd.c": "Add STATUS command parser branch"},
                "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
                "constraints": ["Do not modify vendor HAL"],
                "risk_level": "medium",
                "stop_conditions": ["If more files are needed, stop and expand contract"],
                "inputs": {"chip_family": "stm32f4", "execution_model": "freertos"},
            },
        }
    )
    app_file.write_text("after\n", encoding="utf-8")
    payload = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "claude", "model": "sonnet"},
            "changed_files": ["App/uart_cmd.c"],
            "change_summary_by_file": {"App/uart_cmd.c": "Added STATUS parser branch"},
            "notes": ["No vendor files touched"],
        }
    )

    assert payload["artifact_path"].replace("\\", "/").endswith(".embedded_ai/workflow/generated-changes/uart-status-001.json")
    assert payload["generator"]["agent"] == "claude"
    assert payload["observed_changed_files"] == ["App/uart_cmd.c"]
    assert payload["observed_diff"] == {
        "added": [],
        "modified": ["App/uart_cmd.c"],
        "deleted": [],
    }
    assert len(payload["observed_diff_entries"]) == 1
    assert payload["observed_diff_entries"][0]["path"] == "App/uart_cmd.c"
    assert payload["observed_diff_entries"][0]["status"] == "modified"
    assert payload["observed_diff_entries"][0]["before_hash"] != payload["observed_diff_entries"][0]["after_hash"]
    assert len(payload["patch_hunks"]) == 1
    assert payload["patch_hunks"][0]["path"] == "App/uart_cmd.c"
    assert payload["patch_hunks"][0]["status"] == "modified"
    assert payload["patch_hunks"][0]["hunks"][0]["removed_lines"] == ["before"]
    assert payload["patch_hunks"][0]["hunks"][0]["added_lines"] == ["after"]


def test_run_feature_intake_tool_is_exposed_from_public_tool_entrypoints(tmp_path: Path) -> None:
    payload = run_feature_intake_tool(
        {
            "project_root": str(tmp_path),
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
    )

    assert payload["can_proceed"] is True
    assert payload["confirmed_facts"]["feature_type"] == "display_game"
    assert payload["confirmed_facts"]["suggested_acceptance_target"] == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }


def test_record_hardware_acceptance_tool_persists_matrix_and_release_gate(tmp_path: Path) -> None:
    payload = record_hardware_acceptance_tool(
        {
            "project_root": str(tmp_path),
            "hardware_results": {
                "stm32f1_baremetal": True,
                "stm32f4_baremetal": True,
                "stm32f4_freertos": True,
                "stm32h7_freertos": True,
            },
            "updated_by": "tester",
            "notes": ["full matrix complete"],
        }
    )

    assert payload["release_gate"]["release_ready"] is True
    assert payload["artifact_path"].replace("\\", "/").endswith(".embedded_ai/reports/hardware_acceptance_matrix.json")


def test_record_hardware_acceptance_from_report_tool_promotes_successful_real_report(tmp_path: Path) -> None:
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
    report_path = tmp_path / "report.json"
    report_path.write_text(
        '{"final_state":"terminate","execution_plan":{"adapter_mode":"real","execution_mode":"execute"},"stage_execution":{"build":"execute","flash":"execute","verify":"execute"}}',
        encoding="utf-8",
    )

    payload = record_hardware_acceptance_from_report_tool(
        {
            "project_root": str(tmp_path),
            "report_path": str(report_path),
            "updated_by": "tester",
        }
    )

    assert payload["updated"] is True
    assert payload["formal_target"] == "stm32f1_baremetal"
    assert payload["release_gate"]["release_ready"] is False


def test_record_hardware_acceptance_from_report_tool_rejects_dry_run_report(tmp_path: Path) -> None:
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
    report_path = tmp_path / "report.json"
    report_path.write_text(
        '{"final_state":"terminate","execution_plan":{"adapter_mode":"real","execution_mode":"dry_run"},"stage_execution":{"build":"dry_run","flash":"dry_run","verify":"dry_run"}}',
        encoding="utf-8",
    )

    payload = record_hardware_acceptance_from_report_tool(
        {
            "project_root": str(tmp_path),
            "report_path": str(report_path),
            "updated_by": "tester",
        }
    )

    assert payload["updated"] is False
    assert payload["reason"] == "report_not_real_execute_success"


def test_record_feature_acceptance_tool_persists_manual_observation_feature_closure(tmp_path: Path) -> None:
    GovernanceWorkspace(tmp_path).write_feature_context(
        {
            "can_proceed": False,
            "blocking_unknown_keys": ["machine_observable_acceptance"],
            "next_action": "resolve_unknowns",
            "unknowns": [],
            "confirmed_facts": {
                "project_root": str(tmp_path),
                "feature_goal": "Implement a dinosaur jump game on OLED",
                "feature_type": "display_game",
                "acceptance_mode": "lcd_manual_observation",
                "display_controller": "SH1106",
                "display_bus": "spi",
                "display_resolution": "128x64",
                "display_pins": {"sck": "PB3", "mosi": "PB5", "dc": "PB4", "res": "PB8", "cs": "GND"},
                "input_bindings": {
                    "jump": {
                        "mode": "any_of",
                        "pins": ["PC1", "PC2", "PC3"],
                        "active_level": "low",
                    }
                },
            },
        }
    )

    payload = record_feature_acceptance_tool(
        {
            "project_root": str(tmp_path),
            "passed": True,
            "updated_by": "tester",
            "summary": "User observed the game rendering and jump interaction on OLED.",
            "observations": ["title rendered", "dino jump responsive", "obstacle speed acceptable"],
        }
    )

    assert payload["passed"] is True
    assert payload["acceptance_mode"] == "lcd_manual_observation"
    assert payload["closure_status"]["status"] == "closed"
    assert payload["closure_status"]["stage"] == "complete"
    assert payload["artifact_path"].replace("\\", "/").endswith(".embedded_ai/reports/feature_acceptance_current.json")
    assert payload["history_path"].replace("\\", "/").endswith(".embedded_ai/reports/feature_acceptance_history/")


def test_record_feature_acceptance_tool_rejects_missing_feature_context(tmp_path: Path) -> None:
    payload = record_feature_acceptance_tool(
        {
            "project_root": str(tmp_path),
            "passed": True,
            "updated_by": "tester",
            "summary": "No feature context",
        }
    )

    assert payload["recorded"] is False
    assert payload["reason"] == "feature_context_missing"


def test_plan_variant_execution_tool_returns_json_safe_payload(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        '{"verification_mode":"serial+tcp","required_frames":["BOOT:OK","HEARTBEAT:OK"]}',
        encoding="utf-8",
    )
    (variant_root / "manifests" / "execution_plan.json").write_text(
        '{"makefile":"Makefile","firmware_elf":"firmware.elf","board_cfg":"openocd/acceptance.cfg","serial_port":null,"serial_baudrate":115200,"tcp_host":"127.0.0.1","tcp_port":9000,"verification_mode":"serial+tcp"}',
        encoding="utf-8",
    )
    (variant_root / "manifests" / "variant_manifest.json").write_text(
        '{"source_project":"demo","project_family":"cubemx_keil","chip_name":"STM32F103RC","backend":"keil_openocd","mutation_policy":"read_only_source","bootstrap_mode":"derive_from_detected_project"}',
        encoding="utf-8",
    )

    original_which = planner_module.shutil.which

    def fake_locator(tool_name: str) -> str | None:
        if tool_name in {"make", "arm-none-eabi-gcc", "openocd"}:
            return f"C:/tools/{tool_name}.exe"
        return original_which(tool_name)

    planner_module.shutil.which = fake_locator
    try:
        payload = plan_variant_execution_tool(
            {
                "variant_root": str(variant_root),
                "records_dir": str(tmp_path / "records"),
                "locks_dir": str(tmp_path / "locks"),
                "target_id": "board-a",
                "runtime_inputs": {
                    "makefile": "Makefile",
                    "firmware_elf": "firmware.elf",
                    "serial_port": "COM4",
                    "serial_baudrate": 115200,
                    "tcp_host": "127.0.0.1",
                    "tcp_port": 9000,
                },
            }
        )
    finally:
        planner_module.shutil.which = original_which

    assert payload["can_execute"] is True
    assert payload["missing_tools"] == []
    assert payload["backend_hint"] == "openocd"
    assert payload["loop_request"]["flash_backend"] == "openocd"
    assert payload["loop_request"]["board_cfg"] == str(variant_root / "openocd" / "acceptance.cfg")
