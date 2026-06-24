from pydantic import BaseModel


class OracleGovernanceRecord(BaseModel):
    changed: bool
    requires_approval: bool
    requires_baseline_reconfirmation: bool
