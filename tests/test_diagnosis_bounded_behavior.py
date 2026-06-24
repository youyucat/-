from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.diagnosis.service import DiagnosisService


def test_diagnosis_service_distinguishes_verification_script_fault_from_firmware_fault() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "verification helper crashed with traceback"},
        ],
        verify_result=StepResult(False, "verification helper crashed with traceback"),
    )

    assert result.technical_category == "verification_script"
    assert result.auto_repair_allowed is False


def test_diagnosis_service_marks_serial_port_busy_as_non_repairable() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)"},
        ],
        verify_result=StepResult(False, "failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)"),
    )

    assert result.technical_category == "serial_port_busy"
    assert result.auto_repair_allowed is False


def test_diagnosis_service_marks_serial_no_data_as_repairable() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "no serial data captured before timeout"},
        ],
        verify_result=StepResult(False, "no serial data captured before timeout"),
    )

    assert result.technical_category == "serial_no_data"
    assert result.auto_repair_allowed is True
