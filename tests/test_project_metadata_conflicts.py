from pathlib import Path

import pytest

from embedded_ai_toolchain.bootstrap.detector import ProjectDetector
from embedded_ai_toolchain.bootstrap.uvproj_parser import parse_uvprojx_device
from embedded_ai_toolchain.domain.models import ProjectProfile, TargetManifest
from embedded_ai_toolchain.intake.service import IntakeService


def test_project_detector_reports_chip_identity_conflict_for_ioc_uvprojx_mismatch(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "Mcu.Name=STM32F103RC\nMcu.Package=LQFP64\nPA9.GPIO_Label=USART1_TX\nRCC.HSE_VALUE=8000000\n",
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "demo.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411CE</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "cubemx_keil"
    assert result.chip_name == "STM32F103RC"
    assert result.project_device == "STM32F411CE"
    assert result.conflict_keys == ["chip_identity_conflict"]


def test_intake_blocks_conflict_keys_like_blocking_unknowns() -> None:
    profile = ProjectProfile(
        schema_version="1.0",
        project_name="demo",
        project_root="C:/demo",
        scenario="baremetal",
        governance_mode="checkpoint",
        toolchain_name="arm-gcc",
        verification_mode="serial+tcp",
        auto_repair_scope=["build_config"],
    )
    manifest = TargetManifest(
        schema_version="1.0",
        chip_name="STM32F103C8T6",
        package="LQFP48",
        flash_kb=64,
        ram_kb=20,
        debug_interface="swd",
        clock_source="hse",
        pin_map={"uart1_tx": "PA9", "uart1_rx": "PA10"},
    )

    with pytest.raises(ValueError, match="blocking unknowns: \\['chip_identity_conflict'\\]"):
        IntakeService().build_context(
            project_profile=profile,
            target_manifest=manifest,
            unknowns=[],
            baseline_path=None,
            conflict_keys=["chip_identity_conflict"],
        )


def test_project_detector_treats_wildcard_device_alias_as_non_conflict(tmp_path: Path) -> None:
    (tmp_path / "watch.ioc").write_text(
        "Mcu.Name=STM32F411RET6\nMcu.CPN=STM32F411RET6\n",
        encoding="utf-8",
    )
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "watch.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_device == "STM32F411RETx"
    assert result.conflict_keys == []


def test_project_detector_ignores_ambiguous_unmatched_uvprojx_candidates(tmp_path: Path) -> None:
    (tmp_path / "demo.ioc").write_text(
        "Mcu.Name=STM32F103RC\nMcu.CPN=STM32F103RCT6\n",
        encoding="utf-8",
    )
    first = tmp_path / "MDK-ARM"
    first.mkdir()
    (first / "backup_a.uvprojx").write_text(
        "<Project><Targets><Target><TargetOption><TargetCommonOption><Device>STM32F411RETx</Device></TargetCommonOption></TargetOption></Target></Targets></Project>",
        encoding="utf-8",
    )
    second = tmp_path / "MDK-ARM-copy"
    second.mkdir()
    (second / "backup_b.uvprojx").write_text(
        "<Project><Targets><Target><TargetOption><TargetCommonOption><Device>STM32F411CEUx</Device></TargetCommonOption></TargetOption></Target></Targets></Project>",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "cubemx_keil"
    assert result.project_device is None
    assert result.conflict_keys == []


def test_parse_uvprojx_device_returns_none_for_malformed_xml(tmp_path: Path) -> None:
    project = tmp_path / "broken.uvprojx"
    project.write_text("<Project><Device>", encoding="utf-8")

    assert parse_uvprojx_device(project) is None


def test_project_detector_returns_unknown_for_ambiguous_multiple_ioc_files(tmp_path: Path) -> None:
    (tmp_path / "demo_a.ioc").write_text("Mcu.Name=STM32F103RC\nMcu.CPN=STM32F103RCT6\n", encoding="utf-8")
    (tmp_path / "demo_b.ioc").write_text("Mcu.Name=STM32F411RE\nMcu.CPN=STM32F411RET6\n", encoding="utf-8")
    mdk = tmp_path / "MDK-ARM"
    mdk.mkdir()
    (mdk / "watch.uvprojx").write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<Project><Targets><Target><TargetOption><TargetCommonOption>
<Device>STM32F411RETx</Device>
</TargetCommonOption></TargetOption></Target></Targets></Project>""",
        encoding="utf-8",
    )

    result = ProjectDetector().detect(tmp_path)

    assert result.project_family == "unknown"
    assert result.chip_name is None
    assert result.project_device is None
    assert result.conflict_keys == []
