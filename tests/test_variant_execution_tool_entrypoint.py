from pathlib import Path
import json

import embedded_ai_toolchain.bootstrap.variant_execution_service as planner_module
from embedded_ai_toolchain.tool_entrypoints import plan_variant_execution_tool
from embedded_ai_toolchain.bootstrap.variant_generator import AcceptanceVariantGenerator
from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


def test_plan_variant_execution_tool_returns_json_safe_loop_payload(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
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
    assert payload["loop_request"]["serial_expect"] == "BOOT:OK"
    assert payload["loop_request"]["tcp_expect"] == "HEARTBEAT:OK"
    assert payload["loop_request"]["records_dir"].endswith("records")


def test_plan_variant_execution_tool_uses_generated_makefile_default_from_variant(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    variant_root = AcceptanceVariantGenerator().generate(
        project_root=source,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["openocd", "jlink"],
            uart_candidate="usart1",
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_openocd",
            build_backend="keil-mdk",
            flash_backend="openocd",
            supported=True,
            reasons=[],
        ),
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
                    "serial_port": "COM4",
                },
            }
        )
    finally:
        planner_module.shutil.which = original_which

    assert payload["can_execute"] is True
    assert payload["missing_tools"] == []
    assert payload["loop_request"]["makefile"] == str(variant_root / "project" / "Makefile")
    assert Path(payload["loop_request"]["makefile"]).exists()


def test_plan_variant_execution_tool_surfaces_missing_environment_tools(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "source"
    source.mkdir()
    variant_root = AcceptanceVariantGenerator().generate(
        project_root=source,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["openocd", "jlink"],
            uart_candidate="usart1",
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_openocd",
            build_backend="keil-mdk",
            flash_backend="openocd",
            supported=True,
            reasons=[],
        ),
    )

    def fake_locator(tool_name: str) -> str | None:
        return None

    monkeypatch.setattr(planner_module.shutil, "which", fake_locator)

    payload = plan_variant_execution_tool(
        {
            "variant_root": str(variant_root),
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
            "target_id": "board-a",
            "runtime_inputs": {
                "serial_port": "COM4",
            },
        }
    )

    assert payload["can_execute"] is False
    assert payload["missing_tools"] == ["make", "arm-none-eabi-gcc", "openocd"]
    assert payload["loop_request"]["flash_backend"] == "openocd"


def test_variant_execution_planner_adapter_contract_matches_selected_backend(tmp_path: Path) -> None:
    planner = planner_module.VariantExecutionPlanner()

    contract = planner.adapter_contract(build_backend="keil-mdk", flash_backend="jlink")

    assert contract.plan.adapter_name == "keil-mdk-jlink"
    assert contract.plan.build == ["build"]
    assert contract.plan.flash == ["flash"]
    assert contract.plan.dry_run_supported is True
