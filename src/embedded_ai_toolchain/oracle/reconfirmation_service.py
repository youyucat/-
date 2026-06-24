from embedded_ai_toolchain.contracts.oracle_governance import OracleGovernanceRecord


class OracleReconfirmationService:
    def evaluate(self, changed: bool, require_approval: bool) -> OracleGovernanceRecord:
        return OracleGovernanceRecord(
            changed=changed,
            requires_approval=require_approval,
            requires_baseline_reconfirmation=changed,
        )
