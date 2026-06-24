import json
from datetime import UTC, datetime

from embedded_ai_toolchain.contracts.feature_acceptance import FeatureAcceptanceRecord, FeatureAcceptanceRequest
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def _closure_status(*, passed: bool, acceptance_mode: str | None) -> dict[str, object]:
    if passed:
        return {
            "status": "closed",
            "stage": "complete",
            "reason": "manual_feature_acceptance_recorded"
            if acceptance_mode == "lcd_manual_observation"
            else "feature_acceptance_recorded",
        }
    return {
        "status": "open",
        "stage": "repair",
        "reason": "feature_acceptance_failed",
    }


def run_feature_acceptance(request: FeatureAcceptanceRequest) -> FeatureAcceptanceRecord:
    workspace = GovernanceWorkspace(request.project_root)
    context_path = workspace.context_root / "feature-current.json"
    if not context_path.exists():
        return FeatureAcceptanceRecord(
            recorded=False,
            reason="feature_context_missing",
            passed=request.passed,
            updated_by=request.updated_by,
            summary=request.summary,
            observations=list(request.observations),
            closure_status={"status": "open", "stage": "feature_intake", "reason": "feature_context_missing"},
            history_path=str(workspace.feature_acceptance_history_root) + "\\",
        )

    feature_context = json.loads(context_path.read_text(encoding="utf-8"))
    confirmed_facts = dict(feature_context.get("confirmed_facts") or {})
    acceptance_mode = str(confirmed_facts.get("acceptance_mode") or "") or None
    feature_goal = str(confirmed_facts.get("feature_goal") or "") or None
    feature_type = str(confirmed_facts.get("feature_type") or "") or None
    closure_status = _closure_status(passed=request.passed, acceptance_mode=acceptance_mode)
    payload = {
        "schema_version": "1",
        "recorded": True,
        "reason": None,
        "passed": request.passed,
        "acceptance_mode": acceptance_mode,
        "feature_goal": feature_goal,
        "feature_type": feature_type,
        "updated_by": request.updated_by,
        "summary": request.summary,
        "observations": list(request.observations),
        "linked_report_path": str(request.report_path) if request.report_path is not None else None,
        "confirmed_facts": confirmed_facts,
        "closure_status": closure_status,
        "recorded_at": datetime.now(UTC).isoformat(),
    }
    artifact_path, history_file_path = workspace.write_feature_acceptance(payload)
    return FeatureAcceptanceRecord(
        **payload,
        artifact_path=str(artifact_path),
        history_path=str(workspace.feature_acceptance_history_root) + "\\",
    )
