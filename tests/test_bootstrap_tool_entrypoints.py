from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import (
    run_bootstrap_and_intake_and_plan_tool,
    run_bootstrap_and_intake_tool,
    run_bootstrap_tool,
)
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def test_run_bootstrap_tool_returns_variant_path_for_detected_keil_project(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_tool({"project_root": str(tmp_path)})

    assert payload["classification"] == "needs_acceptance_variant"
    assert payload["variant_path"] is not None
    assert payload["backend_match"]["selected_backend"] == "keil_openocd"


def test_run_bootstrap_and_intake_tool_turns_detected_project_into_phase0_response(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_and_intake_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "needs_acceptance_variant"
    assert payload["intake"]["can_proceed"] is True
    assert payload["intake"]["normalized_target_manifest"]["chip_name"] == "STM32F103RC"


def test_run_bootstrap_and_intake_tool_blocks_phase0_on_chip_identity_conflict(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\nMcu.CPN=STM32F103RCT6\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    payload = run_bootstrap_and_intake_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["detection"]["conflict_keys"] == ["chip_identity_conflict"]
    assert payload["intake"]["can_proceed"] is False
    assert payload["intake"]["next_action"] == "resolve_unknowns"
    assert payload["intake"]["blocking_unknown_keys"] == ["chip_identity_conflict"]


def test_run_bootstrap_tool_creates_managed_project_for_empty_root(tmp_path: Path) -> None:
    payload = run_bootstrap_tool({"project_root": str(tmp_path)})

    assert payload["classification"] == "no_project_detected"
    assert payload["variant_path"] is not None
    assert payload["detection"]["project_family"] == "unknown"


def test_run_bootstrap_and_intake_tool_uses_generated_project_for_empty_root(tmp_path: Path) -> None:
    payload = run_bootstrap_and_intake_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "no_project_detected"
    assert payload["bootstrap"]["variant_path"] is not None
    assert payload["intake"]["can_proceed"] is False
    assert payload["intake"]["next_action"] == "resolve_unknowns"
    assert "chip_name" in payload["intake"]["blocking_unknown_keys"]
    assert payload["intake"]["normalized_project_profile"]["project_root"].endswith("acceptance_v1")


def test_run_bootstrap_and_intake_and_plan_tool_reports_missing_runtime_inputs_for_detected_project(
    tmp_path: Path,
) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_and_intake_and_plan_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "needs_acceptance_variant"
    assert payload["intake"]["can_proceed"] is True
    assert payload["loop_plan"]["can_execute"] is False
    assert payload["loop_plan"]["backend_hint"] == "openocd"
    assert payload["loop_plan"]["missing_inputs"] == ["serial_port"]


def test_run_bootstrap_and_intake_and_plan_tool_stops_at_phase0_for_empty_root(tmp_path: Path) -> None:
    payload = run_bootstrap_and_intake_and_plan_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "no_project_detected"
    assert payload["intake"]["can_proceed"] is False
    assert payload["loop_plan"] is None


def test_run_bootstrap_and_intake_and_plan_tool_stops_at_phase0_for_chip_conflict(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text("Mcu.Name=STM32F103RC\nMcu.CPN=STM32F103RCT6\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    payload = run_bootstrap_and_intake_and_plan_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["detection"]["conflict_keys"] == ["chip_identity_conflict"]
    assert payload["intake"]["can_proceed"] is False
    assert payload["loop_plan"] is None


def test_run_bootstrap_and_intake_and_plan_tool_blocks_unsupported_workspace_root(tmp_path: Path) -> None:
    first = tmp_path / "1_FreeRTOS_template"
    second = tmp_path / "2_FreeRTOS_Semaphore"
    (first / "MDK-ARM").mkdir(parents=True)
    (second / "MDK-ARM").mkdir(parents=True)
    (first / "demo.ioc").write_text("Mcu.Name=STM32F411RETx\n", encoding="utf-8")
    (second / "demo.ioc").write_text("Mcu.Name=STM32F411RETx\n", encoding="utf-8")
    (first / "MDK-ARM" / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")
    (second / "MDK-ARM" / "demo.uvprojx").write_text("<Project></Project>", encoding="utf-8")

    payload = run_bootstrap_and_intake_and_plan_tool({"project_root": str(tmp_path)})

    assert payload["bootstrap"]["classification"] == "unsupported"
    assert payload["intake"]["can_proceed"] is False
    assert payload["intake"]["blocking_unknown_keys"] == ["project_family"]
    assert payload["loop_plan"] is None


def test_run_bootstrap_and_intake_and_plan_tool_plans_ready_keil_project_without_variant_manifest(
    tmp_path: Path,
) -> None:
    fake_uv4 = tmp_path / "UV4.exe"
    fake_jlink = tmp_path / "JLink.exe"
    fake_uv4.write_text("fake", encoding="utf-8")
    fake_jlink.write_text("fake", encoding="utf-8")
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F411RETx",
                "Mcu.CPN=STM32F411RET6",
                "Mcu.Package=LQFP64",
                "RCC.HSE_VALUE=25000000",
                "PA9.Signal=USART1_TX",
                "PA10.Signal=USART1_RX",
            ]
        ),
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    build_dir = mdk / "build"
    build_dir.mkdir()
    (build_dir / "demo.hex").write_text("hex", encoding="utf-8")
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
<OutputDirectory>build\\</OutputDirectory>
<OutputName>demo</OutputName>
<CreateHexFile>1</CreateHexFile>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    payload = run_bootstrap_and_intake_and_plan_tool(
        {
            "project_root": str(tmp_path),
            "runtime_inputs": {
                "serial_port": "COM7",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "flash_backend": "jlink",
                "uv4_executable": str(fake_uv4),
                "jlink_executable": str(fake_jlink),
            },
        }
    )

    assert payload["bootstrap"]["classification"] == "ready"
    assert payload["bootstrap"]["variant_path"] is None
    assert payload["bootstrap"]["detection"]["scenario"] == "baremetal"
    assert payload["intake"]["can_proceed"] is True
    assert payload["loop_plan"]["can_execute"] is True
    assert payload["loop_plan"]["backend_hint"] == "jlink"
    assert payload["loop_plan"]["missing_inputs"] == []
    assert payload["loop_plan"]["missing_tools"] == []
    assert payload["loop_plan"]["loop_request"]["build_backend"] == "keil-mdk"
    assert payload["loop_plan"]["loop_request"]["flash_backend"] == "jlink"
    assert payload["loop_plan"]["loop_request"]["make_executable"] == str(fake_uv4)
    assert payload["loop_plan"]["loop_request"]["jlink_executable"] == str(fake_jlink)
    assert payload["loop_plan"]["loop_request"]["jlink_device"] == "STM32F411RET6"
    assert payload["loop_plan"]["loop_request"]["makefile"] == str(mdk / "demo.uvprojx")
    assert payload["loop_plan"]["loop_request"]["firmware_elf"] == str(mdk / "build" / "demo.hex")


def test_run_bootstrap_and_intake_and_plan_tool_preserves_freertos_scenario_and_serial_log_contract(
    tmp_path: Path,
) -> None:
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake", encoding="utf-8")
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F411R(C-E)Tx",
                "Mcu.CPN=STM32F411RET6",
                "Mcu.Package=LQFP64",
                "Mcu.IP0=FREERTOS",
                "PA9.Signal=USART1_TX",
                "PA10.Signal=USART1_RX",
                "RCC.HSE_VALUE=25000000",
            ]
        ),
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    build_dir = mdk / "build"
    build_dir.mkdir()
    (build_dir / "demo.hex").write_text("hex", encoding="utf-8")
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
<OutputDirectory>build\\</OutputDirectory>
<OutputName>demo</OutputName>
<CreateHexFile>1</CreateHexFile>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    payload = run_bootstrap_and_intake_and_plan_tool(
        {
            "project_root": str(tmp_path),
            "runtime_inputs": {
                "serial_port": "COM7",
                "serial_baudrate": 115200,
                "flash_backend": "jlink",
                "jlink_executable": str(fake_jlink),
            },
        }
    )

    assert payload["bootstrap"]["detection"]["scenario"] == "freertos"
    assert payload["bootstrap"]["detection"]["flash_kb"] == 512
    assert payload["bootstrap"]["detection"]["ram_kb"] == 128
    assert payload["intake"]["normalized_project_profile"]["scenario"] == "freertos"
    assert payload["loop_plan"]["can_execute"] is True
    assert payload["loop_plan"]["missing_tools"] == []
    assert payload["loop_plan"]["loop_request"]["serial_expect"] == "this is log task"
    assert payload["loop_plan"]["loop_request"]["serial_request"] is None


def test_run_bootstrap_and_intake_and_plan_tool_uses_feature_context_suggested_acceptance_target(
    tmp_path: Path,
) -> None:
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake", encoding="utf-8")
    GovernanceWorkspace(tmp_path).write_feature_context(
        {
            "can_proceed": True,
            "blocking_unknown_keys": [],
            "next_action": "proceed_to_contract",
            "unknowns": [],
            "confirmed_facts": {
                "project_root": str(tmp_path),
                "feature_goal": "Implement a dinosaur jump game on OLED",
                "feature_type": "display_game",
                "acceptance_mode": "serial_pattern",
                "serial_port": "COM7",
                "serial_expect": "GAME:READY",
                "suggested_acceptance_target": {
                    "type": "serial_pattern",
                    "expect": "GAME:READY",
                },
            },
        }
    )
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F411R(C-E)Tx",
                "Mcu.CPN=STM32F411RET6",
                "Mcu.Package=LQFP64",
                "PA9.Signal=USART1_TX",
                "PA10.Signal=USART1_RX",
            ]
        ),
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    build_dir = mdk / "build"
    build_dir.mkdir()
    (build_dir / "demo.hex").write_text("hex", encoding="utf-8")
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
<OutputDirectory>build\\</OutputDirectory>
<OutputName>demo</OutputName>
<CreateHexFile>1</CreateHexFile>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    payload = run_bootstrap_and_intake_and_plan_tool(
        {
            "project_root": str(tmp_path),
            "runtime_inputs": {
                "flash_backend": "jlink",
                "jlink_executable": str(fake_jlink),
            },
        }
    )

    assert payload["loop_plan"]["can_execute"] is True
    assert payload["loop_plan"]["verification_contract"]["verification_mode"] == "serial"
    assert payload["loop_plan"]["verification_contract"]["serial_oracle"]["port"] == "COM7"
    assert payload["loop_plan"]["verification_contract"]["serial_oracle"]["expect"] == "GAME:READY"
    assert payload["loop_plan"]["loop_request"]["serial_port"] == "COM7"
    assert payload["loop_plan"]["loop_request"]["serial_expect"] == "GAME:READY"
