from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import typer

from embedded_ai_toolchain.release.formal_support_gate import FormalSupportGate
from embedded_ai_toolchain.release.hardware_acceptance import HardwareAcceptanceMatrix
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace
from embedded_ai_toolchain.tool_entrypoints import (
    record_feature_acceptance_tool,
    record_generated_change_tool,
    record_hardware_acceptance_tool,
    record_hardware_acceptance_from_report_tool,
    run_bootstrap_and_intake_and_plan_tool,
    run_bootstrap_and_intake_tool,
    run_bootstrap_tool,
    run_change_contract_tool,
    run_feature_intake_tool,
    run_loop_tool,
)


app = typer.Typer(help="Embedded AI toolchain CLI")


def _json_safe(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    return value


def _emit(payload: dict[str, Any]) -> None:
    typer.echo(json.dumps(_json_safe(payload), indent=2))


def _load_json_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _snapshot_id(prefix: str) -> str:
    return f"{prefix}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"


def _write_workspace_bootstrap(project_root: Path) -> GovernanceWorkspace:
    workspace = GovernanceWorkspace(project_root)
    workspace.write_bridge_files()
    return workspace


def _context_payload(project_root: Path, inspection: dict[str, Any]) -> dict[str, Any]:
    bootstrap = inspection["bootstrap"]
    intake = inspection["intake"]
    detection = bootstrap["detection"]
    backend_match = bootstrap["backend_match"]
    unknowns = [
        {
            "key": item.get("key"),
            "severity": item.get("severity"),
            "question": item.get("question"),
        }
        for item in intake.get("unknowns", [])
    ]
    return {
        "schema_version": "1",
        "confirmed_facts": {
            "project_root": str(project_root),
            "classification": bootstrap["classification"],
            "project_family": detection.get("project_family"),
            "scenario": detection.get("scenario"),
            "chip_name": detection.get("chip_name"),
            "chip_part_number": detection.get("chip_part_number"),
            "package": detection.get("package"),
            "build_backend": detection.get("build_backend"),
            "selected_backend": backend_match.get("selected_backend"),
            "backend_supported": backend_match.get("supported"),
            "variant_path": bootstrap.get("variant_path"),
            "can_proceed": intake.get("can_proceed"),
            "next_action": intake.get("next_action"),
        },
        "unknowns": unknowns,
        "last_question": unknowns[0]["question"] if unknowns else None,
    }


def _workflow_payload(inspection: dict[str, Any], *, stage: str) -> dict[str, Any]:
    bootstrap = inspection["bootstrap"]
    intake = inspection["intake"]
    detection = bootstrap["detection"]
    backend_match = bootstrap["backend_match"]
    profile = intake["normalized_project_profile"]
    return {
        "schema_version": "1",
        "stage": stage,
        "classification": bootstrap["classification"],
        "project_family": detection.get("project_family"),
        "build_backend": detection.get("build_backend"),
        "flash_backend_candidates": detection.get("flash_backend_candidates", []),
        "selected_backend": backend_match.get("selected_backend"),
        "backend_supported": backend_match.get("supported"),
        "backend_reasons": backend_match.get("reasons", []),
        "governance_mode": profile.get("governance_mode"),
        "verification_mode": profile.get("verification_mode"),
        "next_action": intake.get("next_action"),
        "variant_path": bootstrap.get("variant_path"),
    }


def _tool_path(*candidates: str) -> str | None:
    for candidate in candidates:
        located = shutil.which(candidate)
        if located is not None:
            return located
    return None


def _tooling_payload() -> dict[str, dict[str, object]]:
    tooling = {
        "make": _tool_path("make"),
        "arm_gcc": _tool_path("arm-none-eabi-gcc"),
        "openocd": _tool_path("openocd", "openocd.exe"),
        "jlink": _tool_path("JLinkExe", "JLink.exe"),
        "stlink": _tool_path("st-flash", "st_flash.exe"),
        "uv4": _tool_path("UV4", "UV4.exe"),
    }
    return {
        key: {
            "found": value is not None,
            "path": value,
        }
        for key, value in tooling.items()
    }


def _formal_target(project_payload: dict[str, Any]) -> str | None:
    return HardwareAcceptanceMatrix().infer_formal_target(
        project_family=str(project_payload.get("project_family") or ""),
        chip_part_number=str(project_payload.get("chip_part_number") or "") or None,
        chip_name=str(project_payload.get("chip_name") or "") or None,
        scenario=str(project_payload.get("scenario") or "baremetal"),
    )


def _support_tier(project_payload: dict[str, Any], formal_target: str | None) -> str:
    if formal_target is not None:
        return "formal"
    project_family = str(project_payload.get("project_family") or "")
    if project_family in {"cubemx_keil", "cubemx_arm_gcc"}:
        return "experimental"
    return "manual-only"


def _load_hardware_results(project_root: Path | None) -> dict[str, bool]:
    matrix = HardwareAcceptanceMatrix().formal_targets()
    defaults = {target: False for target in matrix}
    if project_root is None:
        return defaults
    path = project_root / ".embedded_ai" / "reports" / "hardware_acceptance_matrix.json"
    if not path.exists():
        return defaults
    try:
        payload = _load_json_file(path)
    except (OSError, json.JSONDecodeError):
        return defaults
    return {
        target: bool(dict(payload.get("hardware_results") or {}).get(target, False))
        for target in matrix
    }


def _project_doctor_payload(project_root: Path) -> dict[str, Any]:
    bootstrap = run_bootstrap_tool({"project_root": str(project_root)})
    tooling = _tooling_payload()
    build_backend = bootstrap["detection"].get("build_backend")
    flash_candidates = list(bootstrap["detection"].get("flash_backend_candidates", []))
    build_ready = True
    if build_backend == "arm-gcc":
        build_ready = tooling["make"]["found"] and tooling["arm_gcc"]["found"]
    elif build_backend == "keil-mdk":
        build_ready = tooling["uv4"]["found"]
    flash_ready = any(tooling.get(candidate, {}).get("found", False) for candidate in flash_candidates)
    formal_target = _formal_target(bootstrap["detection"])
    support_tier = _support_tier(bootstrap["detection"], formal_target)
    release_gate = FormalSupportGate().evaluate(_load_hardware_results(project_root)).model_dump()
    return {
        "classification": bootstrap["classification"],
        "project_family": bootstrap["detection"].get("project_family"),
        "scenario": bootstrap["detection"].get("scenario"),
        "chip_name": bootstrap["detection"].get("chip_name"),
        "chip_part_number": bootstrap["detection"].get("chip_part_number"),
        "build_backend": build_backend,
        "flash_backend_candidates": flash_candidates,
        "selected_backend": bootstrap["backend_match"].get("selected_backend"),
        "backend_supported": bootstrap["backend_match"].get("supported"),
        "backend_reasons": bootstrap["backend_match"].get("reasons", []),
        "support_tier": support_tier,
        "formal_target": formal_target,
        "release_gate": release_gate,
        "ready_for_cli": bool(build_ready and flash_ready),
    }


def _read_change_contract(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    return _load_json_file(path)


def _ensure_mock_generated_change_artifact(project_root: Path, change_contract: dict[str, Any]) -> Path:
    payload = record_generated_change_tool(
        {
            "project_root": str(project_root),
            "batch_id": str(change_contract["batch_id"]),
            "generator": {
                "agent": "embedded-ai-cli",
                "mode": "mock",
            },
            "changed_files": [str(path) for path in change_contract.get("allowed_files", [])],
            "change_summary_by_file": {
                str(path): str(summary)
                for path, summary in dict(change_contract.get("change_intent_by_file") or {}).items()
            },
            "notes": ["mock generated change artifact synthesized by CLI run command"],
        }
    )
    return Path(str(payload["artifact_path"]))


def _ask(question: str) -> str:
    typer.echo(question, err=True)
    return input().strip()


def _resolve_display_bus(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in {"i2c", "spi"}:
        return normalized
    return value.strip()


def _interactive_feature_resolution(
    payload: dict[str, Any],
    response: dict[str, Any],
    *,
    workspace: GovernanceWorkspace,
) -> dict[str, Any]:
    current = response
    for _ in range(20):
        if current.get("can_proceed"):
            return current
        unknown_keys = list(current.get("blocking_unknown_keys", []))
        if not unknown_keys:
            return current
        key = unknown_keys[0]
        changed = _apply_interactive_answer(payload, key)
        current = run_feature_intake_tool(payload)
        workspace.write_feature_context(current)
        if not changed:
            return current
    return current


def _apply_interactive_answer(payload: dict[str, Any], key: str) -> bool:
    if key == "display_controller":
        answer = _ask("OLED controller model?")
        if not answer:
            return False
        payload["display_controller"] = answer
        return True
    if key == "display_bus":
        answer = _ask("Display bus? Enter i2c or spi.")
        if not answer:
            return False
        payload["display_bus"] = _resolve_display_bus(answer)
        return True
    if key == "display_resolution":
        answer = _ask("Display resolution? Example: 128x64")
        if not answer:
            return False
        payload["display_resolution"] = answer
        return True
    if key == "display_pins":
        bus = str(payload.get("display_bus") or "").lower()
        if bus == "i2c":
            scl = _ask("Display SCL pin?")
            sda = _ask("Display SDA pin?")
            if not scl or not sda:
                return False
            payload["display_pins"] = {"scl": scl, "sda": sda}
            return True
        if bus == "spi":
            pins: dict[str, str] = {}
            for field, question in (
                ("sck", "Display SCK pin?"),
                ("mosi", "Display MOSI pin?"),
                ("cs", "Display CS pin?"),
                ("dc", "Display DC pin?"),
                ("res", "Display RES pin?"),
            ):
                answer = _ask(question)
                if not answer:
                    return False
                pins[field] = answer
            payload["display_pins"] = pins
            return True
        answer = _ask("Display pin mapping JSON? Example: {\"scl\":\"PB6\",\"sda\":\"PB7\"}")
        if not answer:
            return False
        try:
            payload["display_pins"] = json.loads(answer)
        except json.JSONDecodeError:
            return False
        return True
    if key == "jump_input":
        mode_answer = _ask("Jump input mode? Enter single or any_of.")
        if not mode_answer:
            return False
        mode = mode_answer.strip().lower()
        pins_answer = _ask("Jump input pins? For multiple pins, separate with commas.")
        if not pins_answer:
            return False
        pins = [item.strip() for item in pins_answer.split(",") if item.strip()]
        if not pins:
            return False
        active_level = _ask("Jump input active level? Enter low or high.")
        if not active_level:
            return False
        payload["input_bindings"] = {
            **dict(payload.get("input_bindings") or {}),
            "jump": {
                "mode": mode,
                "pins": pins,
                "active_level": active_level.strip().lower(),
            },
        }
        return True
    if key == "acceptance_mode":
        answer = _ask("Acceptance mode? Example: lcd_manual_observation or serial_pattern")
        if not answer:
            return False
        payload["acceptance_mode"] = answer
        return True
    if key == "serial_port":
        answer = _ask("Serial port for acceptance? Example: COM7")
        if not answer:
            return False
        payload["serial_port"] = answer
        return True
    if key == "serial_request":
        answer = _ask("Structured serial request for acceptance? Example: GAME:STATE?")
        if not answer:
            return False
        payload["serial_request"] = answer
        return True
    if key == "serial_expect":
        answer = _ask("Structured serial marker for automatic acceptance? Example: GAME:READY")
        if not answer:
            return False
        payload["serial_expect"] = answer
        return True
    if key == "machine_observable_acceptance":
        answer = _ask("Manual observation is not full-auto. Enter a machine-observable mode such as serial_pattern or serial_request_response.")
        if not answer:
            return False
        payload["acceptance_mode"] = answer
        return True
    if key == "feature_type_supported":
        answer = _ask("Supported feature type?")
        if not answer:
            return False
        payload["feature_type"] = answer
        return True
    return False


def _feature_context_path(project_root: Path) -> Path:
    return project_root / ".embedded_ai" / "context" / "feature-current.json"


def _read_feature_context(project_root: Path) -> dict[str, Any] | None:
    path = _feature_context_path(project_root)
    if not path.exists():
        return None
    return _load_json_file(path)


def _require_feature_intake(project_root: Path) -> dict[str, Any]:
    payload = _read_feature_context(project_root)
    if payload is None:
        _emit(
            {
                "next_action": "run_feature_intake",
                "blocking_reason": "feature_intake_missing",
                "feature_context_path": _feature_context_path(project_root),
            }
        )
        raise typer.Exit(code=1)
    if not payload.get("can_proceed", False):
        _emit(
            {
                "next_action": "resolve_unknowns",
                "blocking_reason": "feature_intake_blocked",
                "feature_context_path": _feature_context_path(project_root),
                "blocking_unknown_keys": payload.get("blocking_unknown_keys", []),
                "unknowns": payload.get("unknowns", []),
            }
        )
        raise typer.Exit(code=1)
    return payload


@app.command("init")
def init(project_root: Path) -> None:
    project_root.mkdir(parents=True, exist_ok=True)
    workspace = _write_workspace_bootstrap(project_root)
    context_path = workspace.write_context(
        {
            "schema_version": "1",
            "confirmed_facts": {"project_root": str(project_root)},
            "unknowns": [],
            "last_question": None,
        }
    )
    workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
        "init",
        {
            "schema_version": "1",
            "stage": "init",
            "project_root": str(project_root),
        },
    )
    _emit(
        {
            "project_root": project_root,
            "embedded_ai_root": workspace.root,
            "context_path": context_path,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
            "bridge_files": {
                "agents": project_root / "AGENTS.md",
                "claude": project_root / "CLAUDE.md",
            },
        }
    )


@app.command("inspect")
def inspect(project_root: Path, prefer_variant_generation: bool = True) -> None:
    workspace = _write_workspace_bootstrap(project_root)
    inspection = run_bootstrap_and_intake_tool(
        {
            "project_root": str(project_root),
            "prefer_variant_generation": prefer_variant_generation,
        }
    )
    context_path = workspace.write_context(_context_payload(project_root, inspection))
    workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
        _snapshot_id("inspect"),
        _workflow_payload(inspection, stage="inspect"),
    )
    _emit(
        {
            **inspection,
            "context_path": context_path,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
        }
    )


@app.command("feature-intake")
def feature_intake(
    project_root: Path,
    file: Path = typer.Option(..., "--file"),
    interactive: bool = typer.Option(False, "--interactive"),
) -> None:
    workspace = _write_workspace_bootstrap(project_root)
    payload = _load_json_file(file)
    payload["project_root"] = str(project_root)
    response = run_feature_intake_tool(payload)
    if interactive and not response.get("can_proceed", False):
        response = _interactive_feature_resolution(payload, response, workspace=workspace)
    feature_context_path = workspace.write_feature_context(response)
    workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
        _snapshot_id("feature-intake"),
        {
            "schema_version": "1",
            "stage": "feature-intake",
            "feature_type": response["confirmed_facts"].get("feature_type"),
            "feature_goal": response["confirmed_facts"].get("feature_goal"),
            "can_proceed": response["can_proceed"],
            "next_action": response["next_action"],
            "interactive": interactive,
        },
    )
    _emit(
        {
            "feature_intake": response,
            "feature_context_path": feature_context_path,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
        }
    )


@app.command("contract")
def contract(project_root: Path, file: Path = typer.Option(..., "--file")) -> None:
    _write_workspace_bootstrap(project_root)
    _require_feature_intake(project_root)
    payload = _load_json_file(file)
    payload["project_root"] = str(project_root)
    _emit(run_change_contract_tool(payload))


@app.command("feature-acceptance")
def feature_acceptance(project_root: Path, file: Path = typer.Option(..., "--file")) -> None:
    workspace = _write_workspace_bootstrap(project_root)
    payload = _load_json_file(file)
    payload["project_root"] = str(project_root)
    response = record_feature_acceptance_tool(payload)
    workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
        _snapshot_id("feature-acceptance"),
        {
            "schema_version": "1",
            "stage": "feature-acceptance",
            "passed": response.get("passed"),
            "acceptance_mode": response.get("acceptance_mode"),
            "closure_status": response.get("closure_status"),
            "next_action": "complete" if response.get("passed") else "repair_and_rerun",
        },
    )
    _emit(
        {
            **response,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
        }
    )


@app.command("run")
def run(
    project_root: Path,
    adapter_mode: str = typer.Option("mock", "--adapter-mode"),
    contract_file: Path | None = typer.Option(None, "--contract-file"),
    generated_change_file: Path | None = typer.Option(None, "--generated-change-file"),
    runtime_inputs_file: Path | None = typer.Option(None, "--runtime-inputs-file"),
    success: bool = typer.Option(True, "--success/--failure"),
    target_id: str = typer.Option("cli-target", "--target-id"),
    governance_mode: str = typer.Option("full_auto", "--governance-mode"),
    execution_mode: str = typer.Option("dry_run", "--execution-mode"),
    approval_granted: bool = typer.Option(False, "--approval-granted"),
) -> None:
    workspace = _write_workspace_bootstrap(project_root)
    change_contract = _read_change_contract(contract_file)
    if contract_file is not None:
        _require_feature_intake(project_root)
    generated_change_artifact_path = generated_change_file
    records_dir = project_root / "run_records"
    locks_dir = project_root / "locks"
    run_response: dict[str, Any]
    output_payload: dict[str, Any]

    if adapter_mode == "real":
        runtime_inputs = _load_json_file(runtime_inputs_file) if runtime_inputs_file is not None else {}
        planning = run_bootstrap_and_intake_and_plan_tool(
            {
                "project_root": str(project_root),
                "runtime_inputs": runtime_inputs,
                "records_dir": str(records_dir),
                "locks_dir": str(locks_dir),
                "target_id": target_id,
                "governance_mode": governance_mode,
                "execution_mode": execution_mode,
                "approval_granted": approval_granted,
            }
        )
        context_path = workspace.write_context(_context_payload(project_root, planning))
        workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
            _snapshot_id("plan"),
            _workflow_payload(planning, stage="plan"),
        )
        loop_plan = planning.get("loop_plan")
        if not planning["intake"]["can_proceed"] or not loop_plan or not loop_plan.get("can_execute") or not loop_plan.get(
            "loop_request"
        ):
            _emit(
                {
                    "planning": planning,
                    "context_path": context_path,
                    "workflow_path": workflow_path,
                    "workflow_history_path": workflow_history_path,
                    "run": None,
                    "report_path": None,
                }
            )
            raise typer.Exit(code=1)
        loop_request = dict(loop_plan["loop_request"])
        if change_contract is not None:
            loop_request["change_contract"] = change_contract
        if generated_change_artifact_path is not None:
            loop_request["generated_change_artifact_path"] = str(generated_change_artifact_path)
        run_response = run_loop_tool(loop_request)
        output_payload = {
            "planning": planning,
            "context_path": context_path,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
        }
    else:
        run_payload = {
            "success": success,
            "cold_start": False,
            "target_id": target_id,
            "governance_mode": governance_mode,
            "records_dir": str(records_dir),
            "locks_dir": str(locks_dir),
            "adapter_mode": "mock",
            "execution_mode": execution_mode,
            "approval_granted": approval_granted,
        }
        if change_contract is not None:
            run_payload["change_contract"] = change_contract
            if generated_change_artifact_path is None:
                generated_change_artifact_path = _ensure_mock_generated_change_artifact(project_root, change_contract)
            run_payload["generated_change_artifact_path"] = str(generated_change_artifact_path)
        run_response = run_loop_tool(run_payload)
        workflow_path, workflow_history_path = workspace.write_workflow_snapshot(
            _snapshot_id("run"),
            {
                "schema_version": "1",
                "stage": "run",
                "adapter_mode": "mock",
                "governance_mode": governance_mode,
                "execution_mode": execution_mode,
                "target_id": target_id,
            },
        )
        output_payload = {
            "planning": None,
            "context_path": None,
            "workflow_path": workflow_path,
            "workflow_history_path": workflow_history_path,
        }

    report_path = None
    if run_response.get("run_record_path"):
        run_record_path = Path(str(run_response["run_record_path"]))
        report_payload = json.loads(run_record_path.read_text(encoding="utf-8"))
        report_path = workspace.write_report(run_record_path.stem, {"schema_version": "1", **report_payload})

    _emit(
        {
            **output_payload,
            "run": run_response,
            "report_path": report_path,
        }
    )


@app.command("doctor")
def doctor(project_root: Path | None = typer.Argument(None)) -> None:
    payload: dict[str, Any] = {
        "tooling": _tooling_payload(),
        "project": _project_doctor_payload(project_root) if project_root is not None else None,
    }
    _emit(payload)


@app.command("hardware-acceptance")
def hardware_acceptance(
    project_root: Path,
    file: Path = typer.Option(..., "--file"),
) -> None:
    _write_workspace_bootstrap(project_root)
    payload = _load_json_file(file)
    payload["project_root"] = str(project_root)
    _emit(record_hardware_acceptance_tool(payload))


@app.command("hardware-acceptance-from-report")
def hardware_acceptance_from_report(
    project_root: Path,
    report_file: Path = typer.Option(..., "--report-file"),
    updated_by: str = typer.Option(..., "--updated-by"),
) -> None:
    _write_workspace_bootstrap(project_root)
    _emit(
        record_hardware_acceptance_from_report_tool(
            {
                "project_root": str(project_root),
                "report_path": str(report_file),
                "updated_by": updated_by,
            }
        )
    )


@app.command("plan-run")
def plan_run() -> None:
    typer.echo("embedded-ai-toolchain plan-run: use `run` with governed payloads")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
