from embedded_ai_toolchain.contracts.patch_plan import PatchPlan
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult


class PatchPlanner:
    def build(self, diagnosis: DiagnosisResult, allowed_scope: list[str]) -> PatchPlan:
        risk_level = "medium" if diagnosis.technical_category in {"tcp_verification", "verification"} else "low"
        evidence_bindings = []
        for item in getattr(diagnosis, "evidence_patch_hunks", []):
            path = str(item.get("path"))
            status = str(item.get("status"))
            hunks = item.get("hunks", [])
            evidence_bindings.append(
                {
                    "path": path,
                    "status": status,
                    "hunk_count": len(hunks) if isinstance(hunks, list) else 0,
                }
            )
        return PatchPlan(
            allowed_scope=list(allowed_scope),
            intended_change=f"repair {diagnosis.technical_category} within approved scope",
            risk_level=risk_level,
            acceptance_contract=dict(getattr(diagnosis, "acceptance_contract", {}) or {}),
            evidence_bindings=evidence_bindings,
        )
