from embedded_ai_toolchain.adapters.contract import AdapterContract, AdapterPlan
from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle
from embedded_ai_toolchain.bootstrap.variant_execution_service import VariantExecutionPlanner


def test_adapter_plan_carries_governed_capabilities() -> None:
    plan = AdapterPlan(
        adapter_name="openocd-keil",
        doctor=["doctor"],
        inspect=["inspect"],
        build=["build"],
        flash=["flash"],
        verify=["verify"],
        dry_run_supported=True,
    )

    assert plan.adapter_name == "openocd-keil"
    assert plan.dry_run_supported is True


def test_variant_execution_planner_exposes_adapter_contract() -> None:
    planner = VariantExecutionPlanner()

    contract = planner.adapter_contract(build_backend="arm-gcc", flash_backend="openocd")

    assert isinstance(contract, AdapterContract)
    assert contract.plan.adapter_name == "arm-gcc-openocd"
    assert contract.plan.dry_run_supported is True


def test_real_adapter_bundle_exposes_adapter_contract() -> None:
    bundle = RealCommandAdapterBundle(
        makefile="Makefile",
        board_cfg="board.cfg",
        firmware_elf="firmware.elf",
        serial_port="COM7",
        serial_baudrate=115200,
        tcp_host="127.0.0.1",
        tcp_port=9000,
        build_backend="arm-gcc",
        flash_backend="openocd",
    )

    contract = bundle.adapter_contract()

    assert contract.plan.adapter_name == "arm-gcc-openocd"
    assert contract.plan.verify == ["verify"]
