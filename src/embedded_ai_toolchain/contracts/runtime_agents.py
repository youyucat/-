from pydantic import BaseModel


class RuntimeAgentRecord(BaseModel):
    role: str
    decision: str


class SupervisionChainRecord(BaseModel):
    sequence: list[str]
