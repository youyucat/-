from embedded_ai_toolchain.contracts.repair import RepairRequest, RepairResponse
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult
from embedded_ai_toolchain.repair.patch_planner import PatchPlanner
from embedded_ai_toolchain.repair.service import RepairPolicy, RepairService


def run_repair(request: RepairRequest) -> RepairResponse:
    diagnosis = DiagnosisResult(
        ok=True,
        summary=request.diagnosis_summary,
        category=request.diagnosis_category,
        source_detail=request.diagnosis_source_detail,
        pipeline_stage="verify",
        technical_category=request.diagnosis_category,
        auto_repair_allowed=request.auto_repair_allowed,
        acceptance_contract=dict(request.acceptance_contract),
        evidence_patch_hunks=list(request.evidence_patch_hunks),
    )
    policy = RepairPolicy(
        max_repair_cycles=request.max_repair_cycles,
        allowed_scope=request.allowed_scope,
    )
    decision = policy.decide(request.repair_cycle_count, diagnosis)
    service = RepairService()
    result = service.repair(diagnosis, decision)
    return RepairResponse(
        ok=result.ok,
        summary=result.summary,
        applied_scope=result.applied_scope,
        patch_plan=result.patch_plan or PatchPlanner().build(diagnosis, decision.allowed_scope),
        next_action="return_to_review" if result.ok else "stop_repair",
        budget_exhausted=decision.budget_exhausted,
    )
