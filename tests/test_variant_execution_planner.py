from pathlib import Path
import json

import embedded_ai_toolchain.bootstrap.variant_execution_service as planner_module
import pytest
from embedded_ai_toolchain.agent_api.variant_execution_api import plan_variant_execution
from embedded_ai_toolchain.contracts.verification import SerialOracle
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionRequest
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def test_plan_variant_execution_reports_missing_runtime_inputs_for_generated_variant(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
            }
        ),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "variant_manifest.json").write_text(
        json.dumps(
            {
                "source_project": str(tmp_path / "source"),
                "project_family": "bootstrap_generated",
                "chip_name": "STM32F103RC",
                "backend": "keil_openocd",
                "mutation_policy": "read_only_source",
                "bootstrap_mode": "create_from_empty_root",
            }
        ),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "execution_plan.json").write_text(
        json.dumps(
            {
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
            }
        ),
        encoding="utf-8",
    )

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=variant_root,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
        )
    )

    assert response.can_execute is False
    assert response.backend_hint == "openocd"
    assert response.loop_request is None
    assert response.missing_inputs == ["serial_port"]


def test_plan_variant_execution_builds_real_loop_request_when_runtime_inputs_are_provided(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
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
        if tool_name in {"make", "arm-none-eabi-gcc", "openocd"}:
            return f"C:/tools/{tool_name}.exe"
        return original_which(tool_name)

    planner_module.shutil.which = fake_locator
    try:
        response = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                    target_id="board-a",
                    runtime_inputs={
                        "serial_port": "COM4",
                        "make_executable": str(fake_make),
                    },
                )
            )
    finally:
        planner_module.shutil.which = original_which

    assert response.can_execute is True
    assert response.missing_inputs == []
    assert response.missing_tools == []
    assert response.loop_request is not None
    assert response.loop_request.flash_backend == "openocd"
    assert response.loop_request.board_cfg == str(variant_root / "openocd" / "acceptance.cfg")
    assert response.loop_request.serial_port == "COM4"
    assert response.loop_request.serial_expect == "BOOT:OK"
    assert response.loop_request.tcp_expect == "HEARTBEAT:OK"
    assert response.loop_request.make_executable == str(fake_make)
    assert response.loop_request.makefile == str(variant_root / "project" / "Makefile")
    assert response.loop_request.firmware_elf == str(variant_root / "artifacts" / "acceptance.elf")
    assert response.loop_request.records_dir == tmp_path / "records"


def test_plan_variant_execution_allows_runtime_override_to_jlink_backend(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake")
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
                "chip_part_number": "STM32F103RCT6",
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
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
        if tool_name in {"arm-none-eabi-gcc"}:
            return f"C:/tools/{tool_name}.exe"
        return original_which(tool_name)

    planner_module.shutil.which = fake_locator
    try:
        response = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
                runtime_inputs={
                    "serial_port": "COM4",
                    "make_executable": str(fake_make),
                    "flash_backend": "jlink",
                    "jlink_executable": str(fake_jlink),
                },
            )
        )
    finally:
        planner_module.shutil.which = original_which

    assert response.can_execute is True
    assert response.backend_hint == "jlink"
    assert response.missing_tools == []
    assert response.loop_request is not None
    assert response.loop_request.flash_backend == "jlink"
    assert response.loop_request.board_cfg is None
    assert response.loop_request.jlink_executable == str(fake_jlink)
    assert response.loop_request.jlink_device == "STM32F103RCT6"


def test_plan_variant_execution_reports_missing_environment_tools_even_when_inputs_are_complete(
    tmp_path: Path,
    monkeypatch,
) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
            }
        ),
        encoding="utf-8",
    )

    def fake_locator(tool_name: str) -> str | None:
        return None

    monkeypatch.setattr(planner_module.shutil, "which", fake_locator)

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=variant_root,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
            runtime_inputs={
                "serial_port": "COM4",
            },
        )
    )

    assert response.can_execute is False
    assert response.loop_request is not None
    assert response.missing_inputs == []
    assert response.missing_tools == ["make", "arm-none-eabi-gcc", "openocd"]


def test_plan_variant_execution_supports_keil_native_build_inputs(tmp_path: Path) -> None:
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
        response = plan_variant_execution(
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

    assert response.can_execute is True
    assert response.backend_hint == "openocd"
    assert response.missing_inputs == []
    assert response.missing_tools == []
    assert response.loop_request is not None
    assert response.loop_request.build_backend == "keil-mdk"
    assert response.loop_request.make_executable == str(fake_uv4)
    assert response.loop_request.makefile == str(variant_root / "MDK-ARM" / "OV_Watch.uvprojx")
    assert response.loop_request.firmware_elf == str(variant_root / "MDK-ARM" / "output" / "OV_Watch_NoBoot.hex")
    assert response.loop_request.board_cfg == str(variant_root / "openocd" / "acceptance.cfg")


def test_plan_variant_execution_does_not_treat_uvprojx_as_keil_without_build_backend(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "required_frames": ["BOOT:OK", "HEARTBEAT:OK"],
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
                "uvprojx": "MDK-ARM/OV_Watch.uvprojx",
                "firmware_hex": "MDK-ARM/output/OV_Watch_NoBoot.hex",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
            }
        ),
        encoding="utf-8",
    )

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=variant_root,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
            runtime_inputs={"serial_port": "COM4"},
        )
    )

    assert response.can_execute is False
    assert response.loop_request is None
    assert response.missing_inputs == ["makefile", "firmware_elf"]


def test_plan_variant_execution_rejects_unknown_build_backend(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps({"verification_mode": "serial+tcp"}),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "variant_manifest.json").write_text(
        json.dumps({"backend": "keil_openocd"}),
        encoding="utf-8",
    )
    (variant_root / "manifests" / "execution_plan.json").write_text(
        json.dumps(
            {
                "build_backend": "bazel",
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": "COM4",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Unsupported build_backend"):
        plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
            )
        )


def test_plan_variant_execution_reads_watch_protocol_serial_request_from_contract(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    serial_oracle = SerialOracle(port="COM7", baudrate=115200, request="OV", expect="OK")
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "serial_oracle": serial_oracle.model_dump(),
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": None,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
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
        response = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
                runtime_inputs={
                    "make_executable": str(fake_make),
                },
            )
        )
    finally:
        planner_module.shutil.which = original_which

    assert response.can_execute is True
    assert response.loop_request is not None
    assert response.loop_request.serial_port == "COM7"
    assert response.loop_request.serial_baudrate == 115200
    assert response.loop_request.serial_request == "OV"
    assert response.loop_request.serial_expect == "OK"


def test_plan_variant_execution_allows_runtime_override_to_disable_contract_serial_request(tmp_path: Path) -> None:
    variant_root = tmp_path / "variant"
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    serial_oracle = SerialOracle(port="COM7", baudrate=115200, request="OV", expect="OK")
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "serial+tcp",
                "serial_oracle": serial_oracle.model_dump(),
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": None,
                "serial_baudrate": None,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "verification_mode": "serial+tcp",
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
        response = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
                runtime_inputs={
                    "make_executable": str(fake_make),
                    "serial_request": "",
                },
            )
        )
    finally:
        planner_module.shutil.which = original_which

    assert response.can_execute is True
    assert response.loop_request is not None
    assert response.loop_request.serial_request is None


def test_plan_variant_execution_reports_unsupported_verification_mode_without_fake_missing_input(
    tmp_path: Path,
) -> None:
    variant_root = tmp_path / "variant"
    fake_make = tmp_path / "make.exe"
    fake_make.write_text("fake")
    (variant_root / "contracts").mkdir(parents=True)
    (variant_root / "manifests").mkdir(parents=True)
    (variant_root / "contracts" / "tcp_bridge_contract.json").write_text(
        json.dumps(
            {
                "verification_mode": "uart-only",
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
                "makefile": "project/Makefile",
                "firmware_elf": "artifacts/acceptance.elf",
                "board_cfg": "openocd/acceptance.cfg",
                "serial_port": "COM4",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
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
        response = plan_variant_execution(
            VariantExecutionRequest(
                variant_root=variant_root,
                records_dir=tmp_path / "records",
                locks_dir=tmp_path / "locks",
                target_id="board-a",
                runtime_inputs={
                    "make_executable": str(fake_make),
                },
            )
        )
    finally:
        planner_module.shutil.which = original_which

    assert response.can_execute is False
    assert response.missing_inputs == []
    assert response.missing_tools == ["unsupported verification_mode: uart-only"]


def test_plan_variant_execution_supports_direct_keil_project_root_without_variant_manifests(
    tmp_path: Path,
) -> None:
    fake_uv4 = tmp_path / "UV4.exe"
    fake_jlink = tmp_path / "JLink.exe"
    fake_uv4.write_text("fake")
    fake_jlink.write_text("fake")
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

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=tmp_path,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
            runtime_inputs={
                "serial_port": "COM7",
                "serial_baudrate": 115200,
                "tcp_host": "127.0.0.1",
                "tcp_port": 9000,
                "flash_backend": "jlink",
                "uv4_executable": str(fake_uv4),
                "jlink_executable": str(fake_jlink),
            },
        )
    )

    assert response.can_execute is True
    assert response.backend_hint == "jlink"
    assert response.missing_inputs == []
    assert response.missing_tools == []
    assert response.loop_request is not None
    assert response.loop_request.build_backend == "keil-mdk"
    assert response.loop_request.flash_backend == "jlink"
    assert response.loop_request.make_executable == str(fake_uv4)
    assert response.loop_request.jlink_executable == str(fake_jlink)
    assert response.loop_request.jlink_device == "STM32F411RET6"
    assert response.loop_request.makefile == str(mdk / "demo.uvprojx")
    assert response.loop_request.firmware_elf == str(mdk / "build" / "demo.hex")
    assert response.loop_request.serial_expect == "BOOT:OK"
    assert response.loop_request.serial_request is None


def test_plan_variant_execution_allows_existing_direct_keil_artifact_without_uv4_tool(
    tmp_path: Path,
) -> None:
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake")
    (tmp_path / "demo.ioc").write_text(
        "\n".join(
            [
                "Mcu.Name=STM32F411R(C-E)Tx",
                "Mcu.CPN=STM32F411RET6",
                "Mcu.Package=LQFP64",
                "Mcu.IP0=FREERTOS",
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

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=tmp_path,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
            runtime_inputs={
                "serial_port": "COM7",
                "serial_baudrate": 115200,
                "flash_backend": "jlink",
                "jlink_executable": str(fake_jlink),
            },
        )
    )

    assert response.can_execute is True
    assert response.missing_tools == []
    assert response.loop_request is not None
    assert response.loop_request.make_executable is None
    assert response.loop_request.firmware_elf == str(build_dir / "demo.hex")


def test_plan_variant_execution_derives_serial_verification_contract_from_feature_context(
    tmp_path: Path,
) -> None:
    fake_jlink = tmp_path / "JLink.exe"
    fake_jlink.write_text("fake")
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

    response = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=tmp_path,
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            target_id="board-a",
            runtime_inputs={
                "flash_backend": "jlink",
                "jlink_executable": str(fake_jlink),
            },
        )
    )

    assert response.can_execute is True
    assert response.verification_contract is not None
    assert response.verification_contract.verification_mode == "serial"
    assert response.verification_contract.serial_oracle is not None
    assert response.verification_contract.serial_oracle.port == "COM7"
    assert response.verification_contract.serial_oracle.expect == "GAME:READY"
    assert response.loop_request is not None
    assert response.loop_request.serial_port == "COM7"
    assert response.loop_request.serial_expect == "GAME:READY"
