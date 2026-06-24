from pathlib import Path
import json

from embedded_ai_toolchain.bootstrap.variant_generator import AcceptanceVariantGenerator
from embedded_ai_toolchain.contracts.bootstrap import BootstrapBackendMatch, BootstrapDetectionResult


def test_acceptance_variant_generator_creates_managed_variant_without_mutating_source(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()
    (source / "demo.ioc").write_text("Mcu.Name=STM32F103RC\n", encoding="utf-8")

    variant_path = AcceptanceVariantGenerator().generate(
        project_root=source,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["openocd", "jlink"],
            uart_candidate=None,
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_openocd",
            build_backend="keil-mdk",
            flash_backend="openocd",
            supported=True,
            reasons=[],
        ),
    )

    assert (variant_path / "source_snapshot").exists()
    assert (variant_path / "project" / "Makefile").exists()
    assert (variant_path / "project" / "Core" / "Src" / "main.c").exists()
    assert (variant_path / "contracts" / "tcp_bridge_contract.json").exists()
    assert (variant_path / "manifests" / "execution_plan.json").exists()
    assert json.loads((variant_path / "manifests" / "variant_manifest.json").read_text(encoding="utf-8"))[
        "source_project"
    ] == str(source)


def test_acceptance_variant_generator_can_create_bootstrap_project_for_empty_root(tmp_path: Path) -> None:
    variant_path = AcceptanceVariantGenerator().generate(
        project_root=tmp_path,
        detection=BootstrapDetectionResult(
            project_family="unknown",
            chip_name=None,
            build_backend=None,
            flash_backend_candidates=[],
            uart_candidate=None,
            discovered_files=[],
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend=None,
            build_backend=None,
            flash_backend=None,
            supported=False,
            reasons=["no detected source project"],
        ),
    )

    manifest = json.loads((variant_path / "manifests" / "variant_manifest.json").read_text(encoding="utf-8"))

    assert (variant_path / "project" / "Core" / "Src" / "main.c").exists()
    assert manifest["source_project"] == str(tmp_path)
    assert manifest["project_family"] == "bootstrap_generated"
    assert manifest["bootstrap_mode"] == "create_from_empty_root"


def test_acceptance_variant_generator_writes_execution_defaults_manifest(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()

    variant_path = AcceptanceVariantGenerator().generate(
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

    execution_plan = json.loads((variant_path / "manifests" / "execution_plan.json").read_text(encoding="utf-8"))

    assert execution_plan == {
        "makefile": "project/Makefile",
        "firmware_elf": "artifacts/acceptance.elf",
        "board_cfg": "openocd/acceptance.cfg",
        "serial_port": None,
        "serial_baudrate": 115200,
        "serial_expect": "BOOT:OK",
        "tcp_host": "127.0.0.1",
        "tcp_port": 9000,
        "tcp_expect": "HEARTBEAT:OK",
        "verification_mode": "serial+tcp",
    }


def test_acceptance_variant_generator_writes_minimal_makefile_scaffold(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()

    variant_path = AcceptanceVariantGenerator().generate(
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

    makefile = (variant_path / "project" / "Makefile").read_text(encoding="utf-8")

    assert "all:" in makefile
    assert "artifacts/acceptance.elf" in makefile
    assert "Core/Src/main.c" in makefile
    assert "MAKEFILE_LIST" in makefile


def test_acceptance_variant_generator_writes_minimal_arm_gcc_project_skeleton(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()

    variant_path = AcceptanceVariantGenerator().generate(
        project_root=source,
        detection=BootstrapDetectionResult(
            project_family="cubemx_keil",
            chip_name="STM32F103RC",
            build_backend="keil-mdk",
            flash_backend_candidates=["jlink"],
            uart_candidate="usart1",
        ),
        backend_match=BootstrapBackendMatch(
            selected_backend="keil_jlink",
            build_backend="keil-mdk",
            flash_backend="jlink",
            supported=True,
            reasons=[],
        ),
    )

    startup_stub = (variant_path / "project" / "Core" / "Src" / "startup_stub.c").read_text(encoding="utf-8")
    linker_script = (variant_path / "project" / "linker" / "acceptance.ld").read_text(encoding="utf-8")
    makefile = (variant_path / "project" / "Makefile").read_text(encoding="utf-8")

    assert "acceptance_reset_handler" in startup_stub
    assert "MEMORY" in linker_script
    assert "FLASH" in linker_script
    assert "RAM" in linker_script
    assert "arm-none-eabi-gcc" in makefile
    assert "startup_stub.c" in makefile
    assert "linker/acceptance.ld" in makefile
    assert (variant_path / "openocd" / "acceptance.cfg").exists()


def test_acceptance_variant_generator_emits_uart_acceptance_contract_and_firmware(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()

    variant_path = AcceptanceVariantGenerator().generate(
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

    main_c = (variant_path / "project" / "Core" / "Src" / "main.c").read_text(encoding="utf-8")
    contract = json.loads((variant_path / "contracts" / "tcp_bridge_contract.json").read_text(encoding="utf-8"))
    execution_plan = json.loads((variant_path / "manifests" / "execution_plan.json").read_text(encoding="utf-8"))

    assert "BOOT:OK" in main_c
    assert "HEARTBEAT:OK" in main_c
    assert "USART1" in main_c
    assert "uart1_write_str" in main_c
    assert "USART1_BRR = 0x0045u;" in main_c
    assert contract["verification_mode"] == "serial+tcp"
    assert contract["serial_expect"] == "BOOT:OK"
    assert contract["tcp_expect"] == "HEARTBEAT:OK"
    assert execution_plan["serial_expect"] == "BOOT:OK"
    assert execution_plan["tcp_expect"] == "HEARTBEAT:OK"


def test_acceptance_variant_generator_emits_openocd_config_compatible_with_stlink_defaults(tmp_path: Path) -> None:
    source = tmp_path / "project"
    source.mkdir()

    variant_path = AcceptanceVariantGenerator().generate(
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

    openocd_cfg = (variant_path / "openocd" / "acceptance.cfg").read_text(encoding="utf-8")

    assert "source [find interface/stlink.cfg]" in openocd_cfg
    assert "source [find target/stm32f1x.cfg]" in openocd_cfg
    assert "transport select" not in openocd_cfg
