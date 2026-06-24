from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.contracts.diagnosis import DiagnosisRequest, DiagnosisResponse
from embedded_ai_toolchain.diagnosis.service import DiagnosisService
from embedded_ai_toolchain.safety.recovery_service import RecoveryService


def run_diagnosis(request: DiagnosisRequest) -> DiagnosisResponse:
    service = DiagnosisService()
    result = service.diagnose(
        timeline=request.timeline,
        verify_result=StepResult(ok=False, detail=request.verify_detail),
    )
    recovery = RecoveryService().plan(result.technical_category)
    if result.requires_user_intervention:
        next_action = str(recovery["action"])
    elif not result.auto_repair_allowed:
        next_action = str(recovery["action"])
    else:
        next_action = "proceed_to_repair"
    return DiagnosisResponse(
        ok=result.ok,
        summary=result.summary,
        category=result.category,
        source_detail=result.source_detail,
        next_action=next_action if result.ok else "request_manual_diagnosis",
        pipeline_stage=result.pipeline_stage,
        technical_category=result.technical_category,
        auto_repair_allowed=result.auto_repair_allowed,
        requires_user_intervention=result.requires_user_intervention,
        intervention_type=result.intervention_type,
    )
