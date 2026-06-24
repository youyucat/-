from embedded_ai_toolchain.domain.models import ProjectProfile, TargetManifest, UnknownItem
from embedded_ai_toolchain.intake.service import IntakeService


def test_intake_blocks_when_unknown_is_blocking() -> None:
    service = IntakeService()
    result = service.evaluate_unknowns(
        [
            UnknownItem(
                schema_version="1.0",
                key="debug_port",
                severity="blocking",
                question="Which SWD pins are connected?",
            )
        ]
    )

    assert result.can_proceed is False


def test_intake_marks_project_as_cold_start_without_baseline() -> None:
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

    result = IntakeService().build_context(
        project_profile=profile,
        target_manifest=manifest,
        unknowns=[],
        baseline_path=None,
    )

    assert result.cold_start is True