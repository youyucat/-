from pathlib import Path

from pydantic import BaseModel, Field

from embedded_ai_toolchain.contracts.change_contract import ChangeContract


class LoopRequest(BaseModel):
    success: bool
    cold_start: bool
    target_id: str
    governance_mode: str
    records_dir: Path
    locks_dir: Path
    adapter_mode: str = "mock"
    execution_mode: str = "dry_run"
    approval_granted: bool = False
    requested_real_stages: list[str] = Field(default_factory=list)
    stage_approvals: dict[str, bool] = Field(default_factory=dict)
    runner_backend: str = "recording"
    flash_backend: str = "openocd"
    build_backend: str | None = None
    make_executable: str | None = None
    jlink_executable: str | None = None
    jlink_device: str | None = None
    makefile: str | None = None
    board_cfg: str | None = None
    firmware_elf: str | None = None
    serial_port: str | None = None
    serial_baudrate: int | None = None
    serial_request: str | None = None
    serial_expect: str | None = None
    tcp_host: str | None = None
    tcp_port: int | None = None
    tcp_expect: str | None = None
    oracle_changed: bool = False
    oracle_require_approval: bool = False
    change_contract: ChangeContract | None = None
    generated_change_artifact_path: Path | None = None


class LoopResponse(BaseModel):
    final_state: str
    requires_approval: bool
    approval_reason: str | None
    next_action: str
    run_record_path: Path | None
    summary: str
    hardware_acceptance: dict[str, object] | None = None
    closure_status: dict[str, object] | None = None
    recovery: dict[str, object] | None = None
