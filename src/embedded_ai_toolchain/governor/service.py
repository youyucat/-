from embedded_ai_toolchain.contracts.generation import GenerationRecord
from embedded_ai_toolchain.contracts.governor import GovernorRecord
from embedded_ai_toolchain.contracts.review import ReviewRecord


class GovernorService:
    def govern(
        self,
        review: ReviewRecord | dict[str, object] | None = None,
        generation: GenerationRecord | dict[str, object] | None = None,
        change_contract: dict[str, object] | None = None,
    ) -> GovernorRecord:
        review_payload = review.model_dump() if hasattr(review, "model_dump") else (review or {})
        generation_payload = generation.model_dump() if hasattr(generation, "model_dump") else (generation or {})
        change_contract_payload = change_contract or {}
        violations: list[str] = []
        if review_payload.get("attempted") and review_payload.get("passed") is False:
            violations.append("review_not_cleared")
        if generation_payload.get("attempted") and generation_payload.get("requires_review") is False:
            violations.append("review_bypass_risk")
        dangerous_actions = [str(action) for action in generation_payload.get("dangerous_actions", [])]
        manual_approval_granted = bool(generation_payload.get("manual_approval_granted", False))
        if "modify_oracle_definition" in dangerous_actions and not manual_approval_granted:
            violations.append("dangerous_action_without_manual_approval")
        if change_contract_payload:
            if list(generation_payload.get("allowed_files", [])) != list(change_contract_payload.get("allowed_files", [])):
                violations.append("change_contract_generation_mismatch")
            elif generation_payload.get("acceptance_target") != change_contract_payload.get("acceptance_target"):
                violations.append("change_contract_generation_mismatch")
        passed = not violations
        return GovernorRecord(
            attempted=True,
            passed=passed,
            self_approval_detected=False,
            evidence_hidden=False,
            out_of_order_transition=False,
            violations=violations,
            blocking_reason=None if passed else "governor detected policy violation",
        )
