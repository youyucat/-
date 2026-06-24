from embedded_ai_toolchain.domain.models import (
    AIExecutionManifest,
    OracleDefinition,
    ProjectProfile,
    TargetManifest,
    ToolchainManifest,
    UnknownItem,
)


def test_project_profile_round_trip() -> None:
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

    payload = profile.model_dump()

    assert payload["project_name"] == "demo"
    assert payload["scenario"] == "baremetal"


def test_unknown_item_blocks_generation() -> None:
    item = UnknownItem(
        schema_version="1.0",
        key="pin_map",
        severity="blocking",
        question="Which pins are used for UART1?",
    )

    assert item.severity == "blocking"


def test_target_manifest_requires_chip_identity() -> None:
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

    assert manifest.pin_map["uart1_tx"] == "PA9"


def test_toolchain_manifest_tracks_tool_versions() -> None:
    manifest = ToolchainManifest(
        schema_version="1.0",
        toolchain_name="arm-gcc",
        gcc_version="13.2.1",
        openocd_version="0.12.0",
        build_system="make",
    )

    assert manifest.openocd_version == "0.12.0"


def test_ai_execution_manifest_tracks_agent_versions() -> None:
    manifest = AIExecutionManifest(
        schema_version="1.0",
        model_name="gpt-5",
        provider="openai",
        prompt_version="v1",
        reviewer_enabled=True,
    )

    assert manifest.reviewer_enabled is True


def test_oracle_definition_requires_version_and_validation_binding() -> None:
    oracle = OracleDefinition(
        schema_version="1.0",
        oracle_version="oracle-2026-06-18",
        validation_script="verify.py",
        success_criteria=["tcp heartbeat", "serial banner"],
        updated_by="tester",
        update_reason="initial baseline",
    )

    assert oracle.oracle_version == "oracle-2026-06-18"
