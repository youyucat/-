from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.diagnosis.service import DiagnosisService


def test_diagnosis_service_includes_multiple_evidence_inputs_in_summary() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "tcp timeout"},
        ],
        verify_result=StepResult(False, "tcp timeout"),
    )

    assert "tcp timeout" in result.summary
    assert result.technical_category == "tcp_verification"
