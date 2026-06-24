import json
from pathlib import Path

from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
from embedded_ai_toolchain.adapters.real.bundle import RealCommandAdapterBundle
from embedded_ai_toolchain.adapters.real.preflight import FlashPreflight
from embedded_ai_toolchain.adapters.runner_factory import RunnerFactory
from embedded_ai_toolchain.adapters.runner_policy import RunnerPolicy
from embedded_ai_toolchain.contracts.loop import LoopRequest, LoopResponse
from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from embedded_ai_toolchain.policy.engine import PolicyEngine
from embedded_ai_toolchain.release.hardware_acceptance_promotion import promote_report_to_hardware_acceptance
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace
from embedded_ai_toolchain.runtime.lock_store import FileLockStore
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


def _require_real_value(value: object, field_name: str) -> object:
    if value is None:
        raise ValueError(f"{field_name} is required when adapter_mode='real'")
    return value


def _resolve_board_cfg(request: LoopRequest) -> str:
    if request.flash_backend in {"jlink", "stlink"}:
        return request.board_cfg or ""
    return str(_require_real_value(request.board_cfg, "board_cfg"))


def _load_generated_change_record(path: Path | None) -> dict[str, object] | None:
    if path is None or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _attach_hardware_acceptance(path: Path, hardware_acceptance: dict[str, object]) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["hardware_acceptance"] = hardware_acceptance
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _attach_closure_status(path: Path, closure_status: dict[str, object]) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["closure_status"] = closure_status
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _build_closure_status(
    *,
    final_state: str,
    next_action: str,
    hardware_acceptance: dict[str, object] | None,
) -> dict[str, object]:
    acceptance_updated = bool((hardware_acceptance or {}).get("updated", False))
    reason = (hardware_acceptance or {}).get("reason")
    formal_target = (hardware_acceptance or {}).get("formal_target")
    release_gate = (hardware_acceptance or {}).get("release_gate")

    if acceptance_updated:
        return {
            "status": "closed",
            "stage": "complete",
            "reason": "hardware_acceptance_recorded",
            "final_state": final_state,
            "next_action": next_action,
            "hardware_acceptance_updated": True,
            "formal_target": formal_target,
            "release_gate": release_gate,
        }

    if final_state == "terminate":
        return {
            "status": "open",
            "stage": "hardware_acceptance",
            "reason": reason or "hardware_acceptance_pending",
            "final_state": final_state,
            "next_action": next_action,
            "hardware_acceptance_updated": False,
            "formal_target": formal_target,
            "release_gate": release_gate,
        }

    return {
        "status": "open",
        "stage": next_action,
        "reason": reason or "loop_not_closed",
        "final_state": final_state,
        "next_action": next_action,
        "hardware_acceptance_updated": acceptance_updated,
        "formal_target": formal_target,
        "release_gate": release_gate,
    }


def run_loop(request: LoopRequest) -> LoopResponse:
    runner_policy = RunnerPolicy()
    decision = runner_policy.decide(
        adapter_mode=request.adapter_mode,
        execution_mode=request.execution_mode,
        approval_granted=request.approval_granted,
        requested_real_stages=request.requested_real_stages,
        stage_approvals=request.stage_approvals,
        runner_backend=request.runner_backend,
    )
    policy_action = decision.policy_action
    stage_execution = decision.stage_execution or {}
    governance_mode = request.governance_mode
    if "unsupported" in stage_execution.values():
        governance_mode = "capability_blocked"
    runner_factory = RunnerFactory()
    recording_runner = runner_factory.create(
        adapter_mode=request.adapter_mode,
        execution_mode=request.execution_mode,
        approval_granted=request.approval_granted,
        requested_real_stages=request.requested_real_stages,
        stage_approvals=request.stage_approvals,
        runner_backend=request.runner_backend,
    )
    if request.adapter_mode == "real":
        preflight = FlashPreflight()
        preflight_ok, preflight_detail = preflight.evaluate(
            target_id=request.target_id,
            board_cfg=request.board_cfg,
            flash_backend=request.flash_backend,
        )
        if not preflight_ok:
            writer = RunRecordWriter(request.records_dir)
            bundle = RealCommandAdapterBundle(
                makefile=str(_require_real_value(request.makefile, "makefile")),
                board_cfg=_resolve_board_cfg(request),
                firmware_elf=str(_require_real_value(request.firmware_elf, "firmware_elf")),
                serial_port=str(_require_real_value(request.serial_port, "serial_port")),
                serial_baudrate=int(_require_real_value(request.serial_baudrate, "serial_baudrate")),
                serial_request=request.serial_request,
                build_backend=request.build_backend,
                make_executable=request.make_executable,
                serial_expect=request.serial_expect,
                tcp_host=str(_require_real_value(request.tcp_host, "tcp_host")),
                tcp_port=int(_require_real_value(request.tcp_port, "tcp_port")),
                tcp_expect=request.tcp_expect,
                execution_mode=request.execution_mode,
                runner_backend=request.runner_backend,
                flash_backend=request.flash_backend,
                stage_execution=stage_execution,
                command_runner=recording_runner,
                jlink_executable=request.jlink_executable,
                target_device=request.jlink_device,
            )
            executor = LoopExecutor(
                bundle,
                policy_engine=PolicyEngine(),
                run_record_writer=writer,
                lock_store=FileLockStore(request.locks_dir),
                governance_mode="capability_blocked",
                policy_action="execute_loop",
                oracle_changed=request.oracle_changed,
                oracle_require_approval=request.oracle_require_approval,
                approval_granted=request.approval_granted,
                change_contract=request.change_contract.model_dump() if request.change_contract is not None else None,
                generated_change_record=_load_generated_change_record(request.generated_change_artifact_path),
            )
            executor.execution_plan_record = {
                "adapter_mode": request.adapter_mode,
                "execution_mode": request.execution_mode,
                "runner_backend": request.runner_backend,
                "build_backend": bundle.build_backend,
                "requested_real_stages": list(request.requested_real_stages),
                "stage_approvals": dict(request.stage_approvals),
                "stage_execution": stage_execution,
                "commands": bundle.command_plan(),
            }
            executor.stage_execution_record = stage_execution
            result = executor._write_run_record(
                "blocked",
                cold_start=request.cold_start,
                requires_approval=False,
                execution_plan=executor.execution_plan_record,
                execution_trace=bundle.execution_trace(),
                stage_execution=stage_execution,
                build_error=None,
                flash_error={"preflight": preflight_detail},
                verify_error=None,
                generation={"attempted": False},
                review={"attempted": False},
                governor={"attempted": False},
                change_contract=request.change_contract.model_dump() if request.change_contract is not None else None,
            )
            hardware_acceptance = None
            closure_status = _build_closure_status(
                final_state="blocked",
                next_action="review_policy_block",
                hardware_acceptance=hardware_acceptance,
            )
            response = LoopResponse(
                final_state="blocked",
                requires_approval=False,
                approval_reason=None,
                next_action="review_policy_block",
                run_record_path=result,
                summary="loop finished with state blocked",
                hardware_acceptance=hardware_acceptance,
                closure_status=closure_status,
                recovery=None,
            )
            if request.records_dir.parent.exists():
                report_path = GovernanceWorkspace(request.records_dir.parent).write_report(
                    Path(result).stem,
                    {"schema_version": "1", **json.loads(Path(result).read_text(encoding="utf-8"))},
                )
                hardware_acceptance = promote_report_to_hardware_acceptance(
                    project_root=request.records_dir.parent,
                    report_path=report_path,
                    updated_by="embedded-ai-loop",
                    notes=["auto-promoted from run_loop"],
                    schema_version="1",
                )
                closure_status = _build_closure_status(
                    final_state="blocked",
                    next_action="review_policy_block",
                    hardware_acceptance=hardware_acceptance,
                )
                _attach_hardware_acceptance(Path(result), hardware_acceptance)
                _attach_hardware_acceptance(report_path, hardware_acceptance)
                _attach_closure_status(Path(result), closure_status)
                _attach_closure_status(report_path, closure_status)
                response = response.model_copy(
                    update={
                        "hardware_acceptance": hardware_acceptance,
                        "closure_status": closure_status,
                    }
                )
            return response
        execution_mode = request.execution_mode
        bundle = RealCommandAdapterBundle(
            makefile=str(_require_real_value(request.makefile, "makefile")),
            board_cfg=_resolve_board_cfg(request),
            firmware_elf=str(_require_real_value(request.firmware_elf, "firmware_elf")),
            serial_port=str(_require_real_value(request.serial_port, "serial_port")),
            serial_baudrate=int(_require_real_value(request.serial_baudrate, "serial_baudrate")),
            serial_request=request.serial_request,
            build_backend=request.build_backend,
            make_executable=request.make_executable,
            serial_expect=request.serial_expect,
            tcp_host=str(_require_real_value(request.tcp_host, "tcp_host")),
            tcp_port=int(_require_real_value(request.tcp_port, "tcp_port")),
            tcp_expect=request.tcp_expect,
            execution_mode=execution_mode,
            runner_backend=request.runner_backend,
            flash_backend=request.flash_backend,
            stage_execution=stage_execution,
            command_runner=recording_runner,
            jlink_executable=request.jlink_executable,
            target_device=request.jlink_device,
        )
    else:
        bundle = MockAdapterBundle(success=request.success)
    writer = RunRecordWriter(request.records_dir)
    executor = LoopExecutor(
        bundle,
        policy_engine=PolicyEngine(),
        run_record_writer=writer,
        lock_store=FileLockStore(request.locks_dir),
        governance_mode=governance_mode,
        policy_action=policy_action,
        oracle_changed=request.oracle_changed,
        oracle_require_approval=request.oracle_require_approval,
        approval_granted=request.approval_granted,
        change_contract=request.change_contract.model_dump() if request.change_contract is not None else None,
        generated_change_record=_load_generated_change_record(request.generated_change_artifact_path),
    )
    if request.adapter_mode == "real":
        executor.execution_plan_record = {
            "adapter_mode": request.adapter_mode,
                "build_backend": bundle.build_backend,
                "execution_mode": request.execution_mode,
                "runner_backend": request.runner_backend,
                "requested_real_stages": list(request.requested_real_stages),
                "stage_approvals": dict(request.stage_approvals),
                "stage_execution": stage_execution,
                "commands": bundle.command_plan(),
            }
        executor.stage_execution_record = stage_execution
        if "unsupported" in stage_execution.values():
            executor.policy_action = "verify_not_supported"
    result = executor.run(cold_start=request.cold_start, target_id=request.target_id)
    hardware_acceptance = None
    response = LoopResponse(
        final_state=result.final_state,
        requires_approval=result.requires_approval,
        approval_reason=result.approval_reason,
        next_action=result.next_action,
        run_record_path=result.run_record_path,
        summary=f"loop finished with state {result.final_state}",
        hardware_acceptance=hardware_acceptance,
        closure_status=None,
        recovery=result.recovery,
    )
    if result.run_record_path is not None and request.records_dir.parent.exists():
        report_path = GovernanceWorkspace(request.records_dir.parent).write_report(
            result.run_record_path.stem,
            {"schema_version": "1", **json.loads(result.run_record_path.read_text(encoding="utf-8"))},
        )
        hardware_acceptance = promote_report_to_hardware_acceptance(
            project_root=request.records_dir.parent,
            report_path=report_path,
            updated_by="embedded-ai-loop",
            notes=["auto-promoted from run_loop"],
            schema_version="1",
        )
        closure_status = _build_closure_status(
            final_state=result.final_state,
            next_action=result.next_action,
            hardware_acceptance=hardware_acceptance,
        )
        _attach_hardware_acceptance(result.run_record_path, hardware_acceptance)
        _attach_hardware_acceptance(report_path, hardware_acceptance)
        _attach_closure_status(result.run_record_path, closure_status)
        _attach_closure_status(report_path, closure_status)
        response = response.model_copy(
            update={
                "hardware_acceptance": hardware_acceptance,
                "closure_status": closure_status,
            }
        )
    return response
