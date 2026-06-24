from pydantic import BaseModel, Field


class AdapterPlan(BaseModel):
    adapter_name: str
    doctor: list[str] = Field(default_factory=list)
    inspect: list[str] = Field(default_factory=list)
    build: list[str] = Field(default_factory=list)
    flash: list[str] = Field(default_factory=list)
    verify: list[str] = Field(default_factory=list)
    dry_run_supported: bool


class AdapterContract(BaseModel):
    plan: AdapterPlan
