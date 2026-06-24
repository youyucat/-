from embedded_ai_toolchain.contracts.oracle_governance import OracleGovernanceRecord
from embedded_ai_toolchain.oracle.reconfirmation_service import OracleReconfirmationService


class OracleService:
    def __init__(self, reconfirmation_service: OracleReconfirmationService | None = None) -> None:
        self.reconfirmation_service = reconfirmation_service or OracleReconfirmationService()

    def evaluate_governance(self, changed: bool, require_approval: bool) -> OracleGovernanceRecord:
        return self.reconfirmation_service.evaluate(changed=changed, require_approval=require_approval)

    def may_update(self, require_approval: bool) -> bool:
        return require_approval

    def requires_baseline_reconfirmation(self, changed: bool) -> bool:
        return changed
