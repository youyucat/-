from pathlib import Path

from pydantic import BaseModel, Field


class BootstrapRequest(BaseModel):
    project_root: Path
    prefer_variant_generation: bool = True


class BootstrapDetectionResult(BaseModel):
    project_family: str
    scenario: str = "baremetal"
    chip_name: str | None = None
    chip_part_number: str | None = None
    project_device: str | None = None
    package: str | None = None
    flash_kb: int | None = None
    ram_kb: int | None = None
    clock_source: str | None = None
    enabled_peripherals: list[str] = Field(default_factory=list)
    build_backend: str | None = None
    flash_backend_candidates: list[str] = Field(default_factory=list)
    uart_candidate: str | None = None
    conflict_keys: list[str] = Field(default_factory=list)
    discovered_files: list[str] = Field(default_factory=list)


class BootstrapBackendMatch(BaseModel):
    selected_backend: str | None = None
    build_backend: str | None = None
    flash_backend: str | None = None
    supported: bool
    reasons: list[str] = Field(default_factory=list)


class BootstrapResponse(BaseModel):
    request: BootstrapRequest
    detection: BootstrapDetectionResult
    classification: str
    backend_match: BootstrapBackendMatch
    variant_path: Path | None = None
    bootstrap_unknowns: list[str] = Field(default_factory=list)
