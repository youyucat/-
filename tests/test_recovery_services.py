from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.diagnosis.service import DiagnosisService
from embedded_ai_toolchain.repair.service import RepairPolicy, RepairService


def test_diagnosis_service_converts_verify_failure_into_diagnosis_result() -> None:
    service = DiagnosisService()

    result = service.diagnose([], StepResult(False, "verify failed"))

    assert result.ok is True
    assert result.category == "verification"
    assert result.source_detail == "verify failed"


def test_repair_policy_blocks_when_budget_is_exhausted() -> None:
    policy = RepairPolicy(max_repair_cycles=1, allowed_scope=["build_config"])
    diagnosis = DiagnosisService().diagnose([], StepResult(False, "verify failed"))

    decision = policy.decide(repair_cycle_count=1, diagnosis=diagnosis)

    assert decision.allowed is False
    assert decision.budget_exhausted is True


def test_repair_service_applies_allowed_scope() -> None:
    policy = RepairPolicy(max_repair_cycles=1, allowed_scope=["build_config"])
    diagnosis = DiagnosisService().diagnose([], StepResult(False, "verify failed"))
    decision = policy.decide(repair_cycle_count=0, diagnosis=diagnosis)

    result = RepairService().repair(diagnosis, decision)

    assert result.ok is True
    assert result.applied_scope == ["build_config"]
