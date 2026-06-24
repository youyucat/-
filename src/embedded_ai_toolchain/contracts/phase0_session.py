from pydantic import BaseModel


class Phase0SessionRecord(BaseModel):
    session_id: str
    project_name: str
    project_root: str
    blocking_unknown_keys: list[str]
    phase0_complete: bool
