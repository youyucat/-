from pydantic import BaseModel


class SupportMatrixEntry(BaseModel):
    name: str
    support_level: str
