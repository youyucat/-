from embedded_ai_toolchain.diagnosis.classifier import DiagnosisClassifier


def test_diagnosis_classifier_separates_verification_script_fault_from_firmware_fault() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "python verify.py crashed"}],
        verify_detail="python verify.py crashed",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "verification_script"
    assert result["auto_repair_allowed"] is False


def test_diagnosis_classifier_marks_serial_port_busy_as_manual() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)"}],
        verify_detail="failed to open COM7: PermissionError(13, '拒绝访问。', None, 5)",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "serial_port_busy"
    assert result["auto_repair_allowed"] is False
    assert result["requires_user_intervention"] is True
    assert result["intervention_type"] == "external_hardware"


def test_diagnosis_classifier_marks_serial_no_data_as_retryable() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "no serial data captured before timeout"}],
        verify_detail="no serial data captured before timeout",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "serial_no_data"
    assert result["auto_repair_allowed"] is True


def test_diagnosis_classifier_marks_serial_pattern_mismatch_as_retryable() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "pattern not found: this is log task"}],
        verify_detail="pattern not found: this is log task",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "serial_pattern_mismatch"
    assert result["auto_repair_allowed"] is True


def test_diagnosis_classifier_marks_serial_read_error_as_manual() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "read error: device disconnected"}],
        verify_detail="read error: device disconnected",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "serial_read_error"
    assert result["auto_repair_allowed"] is False
    assert result["requires_user_intervention"] is True
    assert result["intervention_type"] == "external_hardware"


def test_diagnosis_classifier_keeps_serial_pattern_mismatch_in_software_auto_path() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "pattern not found: GAME:READY"}],
        verify_detail="pattern not found: GAME:READY",
    )

    assert result["technical_category"] == "serial_pattern_mismatch"
    assert result["auto_repair_allowed"] is True
    assert result["requires_user_intervention"] is False
    assert result["intervention_type"] is None
