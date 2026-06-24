from pydantic import BaseModel


class DangerousActionRecord(BaseModel):
    action: str
    risk_level: str
    requires_manual_approval: bool
