from embedded_ai_toolchain.contracts.oracle import OracleRequest, OracleResponse
from embedded_ai_toolchain.oracle.service import OracleService


def run_oracle(request: OracleRequest) -> OracleResponse:
    service = OracleService()
    oracle_governance = service.evaluate_governance(
        changed=request.changed,
        require_approval=request.require_approval,
    )
    may_update = oracle_governance.requires_approval
    requires_baseline_reconfirmation = oracle_governance.requires_baseline_reconfirmation
    next_action = "reconfirm_baseline" if requires_baseline_reconfirmation else "proceed"
    return OracleResponse(
        may_update=may_update,
        requires_baseline_reconfirmation=requires_baseline_reconfirmation,
        oracle_governance=oracle_governance,
        next_action=next_action,
        summary="oracle update requires baseline reconfirmation" if requires_baseline_reconfirmation else "oracle unchanged",
    )
