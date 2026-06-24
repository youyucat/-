from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.contracts.diagnosis_result import DiagnosisResultRecord
from embedded_ai_toolchain.diagnosis.classifier import DiagnosisClassifier
from embedded_ai_toolchain.diagnosis.evidence_service import DiagnosisEvidenceService

DiagnosisResult = DiagnosisResultRecord


class DiagnosisService:
    def __init__(self, evidence_service: DiagnosisEvidenceService | None = None) -> None:
        self.evidence_service = evidence_service or DiagnosisEvidenceService()

    def diagnose(self, timeline: list[dict[str, str | bool]], verify_result: StepResult) -> DiagnosisResult:
        classified = DiagnosisClassifier().classify(timeline=timeline, verify_detail=verify_result.detail)
        return DiagnosisResult(
            ok=not verify_result.ok,
            summary=(
                self.evidence_service.build_summary(
                    timeline=timeline,
                    verify_detail=verify_result.detail,
                    technical_category=str(classified["technical_category"]),
                )
                if not verify_result.ok
                else "no diagnosis required"
            ),
            category="verification",
            source_detail=verify_result.detail,
            pipeline_stage=str(classified["pipeline_stage"]),
            technical_category=str(classified["technical_category"]),
            auto_repair_allowed=bool(classified["auto_repair_allowed"]),
            requires_user_intervention=bool(classified["requires_user_intervention"]),
            intervention_type=(
                str(classified["intervention_type"])
                if classified["intervention_type"] is not None
                else None
            ),
        )
