from embedded_ai_toolchain.contracts.repair_result import RepairDecisionRecord, RepairResultRecord
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult
from embedded_ai_toolchain.repair.patch_planner import PatchPlanner

RepairDecision = RepairDecisionRecord
RepairResult = RepairResultRecord


class RepairPolicy:
    def __init__(self, max_repair_cycles: int, allowed_scope: list[str]) -> None:
        self.max_repair_cycles = max_repair_cycles
        self.allowed_scope = list(allowed_scope)

    def decide(self, repair_cycle_count: int, diagnosis: DiagnosisResult) -> RepairDecision:
        budget_exhausted = repair_cycle_count >= self.max_repair_cycles
        if budget_exhausted:
            return RepairDecision(
                allowed=False,
                allowed_scope=list(self.allowed_scope),
                reason=f"repair budget exhausted for {diagnosis.category}",
                budget_exhausted=True,
            )
        return RepairDecision(
            allowed=True,
            allowed_scope=list(self.allowed_scope),
            reason=f"repair allowed for {diagnosis.category}",
            budget_exhausted=False,
        )


class RepairService:
    def repair(self, diagnosis: DiagnosisResult, decision: RepairDecision) -> RepairResult:
        patch_plan = PatchPlanner().build(diagnosis, decision.allowed_scope)
        if not diagnosis.auto_repair_allowed:
            return RepairResult(
                ok=False,
                summary="auto repair blocked by diagnosis policy",
                applied_scope=[],
                patch_plan=patch_plan,
                stop_reason="diagnosis_blocked_auto_repair",
            )
        if not decision.allowed:
            return RepairResult(
                ok=False,
                summary=decision.reason,
                applied_scope=[],
                patch_plan=patch_plan,
                stop_reason=decision.reason,
            )
        return RepairResult(
            ok=True,
            summary="repair applied",
            applied_scope=list(decision.allowed_scope),
            patch_plan=patch_plan,
            stop_reason=None,
        )
