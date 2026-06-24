from pydantic import BaseModel


class RecoveryAction(BaseModel):
    action: str
    requires_approval: bool
    detail: str
