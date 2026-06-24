from pydantic import BaseModel

from embedded_ai_toolchain.contracts.oracle_governance import OracleGovernanceRecord


class OracleRequest(BaseModel):
    require_approval: bool
    changed: bool


class OracleResponse(BaseModel):
    may_update: bool
    requires_baseline_reconfirmation: bool
    oracle_governance: OracleGovernanceRecord
    next_action: str
    summary: str
