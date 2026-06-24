class DiagnosisClassifier:
    def classify(self, timeline: list[dict[str, str | bool]], verify_detail: str) -> dict[str, object]:
        detail = verify_detail.lower()
        if "verify.py" in detail or "script" in detail or "traceback" in detail:
            technical_category = "verification_script"
            auto_repair_allowed = False
            requires_user_intervention = False
            intervention_type = None
        elif "failed to open" in detail or "permissionerror" in detail or "拒绝访问" in detail or "鎷掔粷璁块棶" in detail:
            technical_category = "serial_port_busy"
            auto_repair_allowed = False
            requires_user_intervention = True
            intervention_type = "external_hardware"
        elif "read error" in detail:
            technical_category = "serial_read_error"
            auto_repair_allowed = False
            requires_user_intervention = True
            intervention_type = "external_hardware"
        elif "no serial data" in detail and "after" in detail and "attempt" in detail:
            technical_category = "serial_output_absent"
            auto_repair_allowed = False
            requires_user_intervention = True
            intervention_type = "external_hardware"
        elif "no serial data" in detail:
            technical_category = "serial_no_data"
            auto_repair_allowed = True
            requires_user_intervention = False
            intervention_type = None
        elif "pattern not found" in detail:
            technical_category = "serial_pattern_mismatch"
            auto_repair_allowed = True
            requires_user_intervention = False
            intervention_type = None
        elif "tcp" in detail:
            technical_category = "tcp_verification"
            auto_repair_allowed = True
            requires_user_intervention = False
            intervention_type = None
        else:
            technical_category = "verification"
            auto_repair_allowed = True
            requires_user_intervention = False
            intervention_type = None
        return {
            "pipeline_stage": "verify",
            "technical_category": technical_category,
            "auto_repair_allowed": auto_repair_allowed,
            "requires_user_intervention": requires_user_intervention,
            "intervention_type": intervention_type,
            "evidence_summary": verify_detail,
        }
