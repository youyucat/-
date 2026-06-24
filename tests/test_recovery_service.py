from embedded_ai_toolchain.safety.recovery_service import RecoveryService


def test_recovery_service_requests_manual_power_cycle_for_hung_target() -> None:
    recovery = RecoveryService().plan("openocd_hung_target")

    assert recovery["action"] == "request_manual_power_cycle"
    assert recovery["requires_approval"] is False


def test_recovery_service_infers_serial_port_busy_incident_from_technical_category() -> None:
    incident = RecoveryService().infer_incident(
        final_state="diagnose",
        diagnosis_category="verification",
        technical_category="serial_port_busy",
    )

    assert incident == "serial_port_busy"


def test_recovery_service_plans_specific_serial_port_busy_recovery() -> None:
    recovery = RecoveryService().plan("serial_port_busy")

    assert recovery["action"] == "fix_serial_port_conflict_and_rerun"
    assert recovery["requires_approval"] is False
    assert recovery["user_action_required"] is True
    assert recovery["intervention_type"] == "external_hardware"


def test_recovery_service_plans_specific_serial_no_data_recovery() -> None:
    recovery = RecoveryService().plan("serial_no_data")

    assert recovery["action"] == "inspect_runtime_output_path"
    assert recovery["requires_approval"] is False
    assert recovery["user_action_required"] is False


def test_recovery_service_plans_specific_serial_read_error_recovery() -> None:
    recovery = RecoveryService().plan("serial_read_error")

    assert recovery["action"] == "fix_serial_link_and_rerun"
    assert recovery["requires_approval"] is False
    assert recovery["user_action_required"] is True
    assert recovery["intervention_type"] == "external_hardware"


def test_recovery_service_infers_flash_link_failure_from_openocd_error() -> None:
    incident = RecoveryService().infer_incident(
        final_state="failed",
        diagnosis_category=None,
        technical_category=None,
        failure_state="flash",
        error_summary={"stderr": "openocd: target not halted"},
    )

    assert incident == "flash_link_error"


def test_recovery_service_plans_specific_flash_link_recovery() -> None:
    recovery = RecoveryService().plan("flash_link_error")

    assert recovery["action"] == "fix_flash_link_and_rerun"
    assert recovery["requires_approval"] is False
    assert recovery["user_action_required"] is True
    assert recovery["intervention_type"] == "external_hardware"
