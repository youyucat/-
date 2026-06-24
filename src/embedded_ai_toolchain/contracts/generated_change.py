from pydantic import BaseModel, Field


class GeneratedChangeRecord(BaseModel):
    schema_version: str = "1"
    batch_id: str
    generator: dict[str, object] = Field(default_factory=dict)
    changed_files: list[str] = Field(default_factory=list)
    observed_changed_files: list[str] = Field(default_factory=list)
    observed_diff: dict[str, list[str]] = Field(default_factory=dict)
    observed_diff_entries: list[dict[str, object]] = Field(default_factory=list)
    patch_hunks: list[dict[str, object]] = Field(default_factory=list)
    workspace_diff_available: bool = False
    change_summary_by_file: dict[str, str] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)
    patch_refs: list[str] = Field(default_factory=list)
    created_at: str | None = None
    artifact_path: str | None = None
