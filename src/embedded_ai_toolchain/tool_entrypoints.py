import json
from pathlib import Path
from typing import Any

from embedded_ai_toolchain.agent_api.bootstrap_api import run_bootstrap
from embedded_ai_toolchain.agent_api.change_contract_api import run_change_contract
from embedded_ai_toolchain.agent_api.diagnosis_api import run_diagnosis
from embedded_ai_toolchain.agent_api.feature_acceptance_api import run_feature_acceptance
from embedded_ai_toolchain.agent_api.feature_intake_api import run_feature_intake
from embedded_ai_toolchain.agent_api.intake_api import run_bootstrap_and_intake, run_bootstrap_intake_and_plan_loop, run_intake
from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.agent_api.oracle_api import run_oracle
from embedded_ai_toolchain.agent_api.repair_api import run_repair
from embedded_ai_toolchain.agent_api.variant_execution_api import plan_variant_execution
from embedded_ai_toolchain.contracts.diagnosis import DiagnosisRequest
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest
from embedded_ai_toolchain.contracts.change_contract import ChangeContract
from embedded_ai_toolchain.contracts.change_contract_api import ChangeContractRequest
from embedded_ai_toolchain.contracts.feature_intake import FeatureIntakeRequest
from embedded_ai_toolchain.contracts.feature_acceptance import FeatureAcceptanceRequest
from embedded_ai_toolchain.contracts.intake import IntakeRequest
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.contracts.oracle import OracleRequest
from embedded_ai_toolchain.contracts.repair import RepairRequest
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionRequest
from embedded_ai_toolchain.generation.service import GenerationService
from embedded_ai_toolchain.release.formal_support_gate import FormalSupportGate
from embedded_ai_toolchain.release.hardware_acceptance import HardwareAcceptanceMatrix
from embedded_ai_toolchain.release.hardware_acceptance_promotion import (
    default_hardware_results,
    hardware_acceptance_path,
    load_existing_hardware_acceptance,
    normalize_hardware_results,
    promote_report_to_hardware_acceptance,
)
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def _json_safe(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "model_dump"):
        return _json_safe(value.model_dump())
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    return value


def _inject_acceptance_target_from_feature_context(payload: dict[str, Any], *, project_root: object | None) -> dict[str, Any]:
    normalized = dict(payload)
    if normalized.get("acceptance_target") not in (None, {}):
        return normalized
    if project_root in (None, ""):
        return normalized
    context_path = GovernanceWorkspace(Path(str(project_root))).context_root / "feature-current.json"
    if not context_path.exists():
        return normalized
    feature_context = json.loads(context_path.read_text(encoding="utf-8"))
    suggested = dict(feature_context.get("confirmed_facts", {}).get("suggested_acceptance_target") or {})
    if suggested:
        normalized["acceptance_target"] = suggested
    return normalized


def run_intake_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_intake(IntakeRequest(**payload))
    return _json_safe(response.model_dump())


def build_generation_packet_tool(payload: dict[str, Any]) -> dict[str, Any]:
    contract_payload = payload.get("change_contract", payload)
    contract_payload = _inject_acceptance_target_from_feature_context(
        dict(contract_payload),
        project_root=payload.get("project_root") or contract_payload.get("project_root"),
    )
    contract = ChangeContract(**contract_payload)
    response = GenerationService().generate(change_contract=contract)
    output = _json_safe(response.model_dump())
    project_root = payload.get("project_root")
    if project_root is not None:
        workspace = GovernanceWorkspace(Path(str(project_root)))
        current_path, history_path = workspace.write_generation_packet(contract.batch_id, output)
        baseline_path = workspace.write_generation_baseline(contract.batch_id)
        output["artifact_paths"] = {
            "generation_current": str(current_path),
            "generation_history": str(history_path),
            "generation_baseline": str(baseline_path),
        }
    return output


def record_generated_change_tool(payload: dict[str, Any]) -> dict[str, Any]:
    project_root = Path(str(payload["project_root"]))
    batch_id = str(payload["batch_id"])
    workspace = GovernanceWorkspace(project_root)
    observed_diff = workspace.compute_workspace_diff_detail(batch_id)
    observed_diff_entries = workspace.compute_workspace_diff_entries(batch_id)
    patch_hunks = workspace.compute_workspace_patch_hunks(batch_id)
    observed_changed_files = workspace.compute_workspace_diff(batch_id)
    workspace_diff_available = bool((workspace.generation_baselines_root / f"{batch_id}.json").exists())
    artifact_path = workspace.write_generated_change_record(
        batch_id,
        {
            "schema_version": str(payload.get("schema_version", "1")),
            "generator": dict(payload.get("generator") or {}),
            "changed_files": [str(path) for path in payload.get("changed_files", [])],
            "observed_changed_files": observed_changed_files,
            "observed_diff": observed_diff,
            "observed_diff_entries": observed_diff_entries,
            "patch_hunks": patch_hunks,
            "workspace_diff_available": workspace_diff_available,
            "change_summary_by_file": {
                str(path): str(summary)
                for path, summary in dict(payload.get("change_summary_by_file") or {}).items()
            },
            "notes": [str(note) for note in payload.get("notes", [])],
            "patch_refs": [str(ref) for ref in payload.get("patch_refs", [])],
        },
    )
    return _json_safe(
        {
            "schema_version": str(payload.get("schema_version", "1")),
            "batch_id": batch_id,
            "generator": dict(payload.get("generator") or {}),
            "changed_files": [str(path) for path in payload.get("changed_files", [])],
            "observed_changed_files": observed_changed_files,
            "observed_diff": observed_diff,
            "observed_diff_entries": observed_diff_entries,
            "patch_hunks": patch_hunks,
            "workspace_diff_available": workspace_diff_available,
            "change_summary_by_file": {
                str(path): str(summary)
                for path, summary in dict(payload.get("change_summary_by_file") or {}).items()
            },
            "notes": [str(note) for note in payload.get("notes", [])],
            "patch_refs": [str(ref) for ref in payload.get("patch_refs", [])],
            "artifact_path": artifact_path,
        }
    )


def record_feature_acceptance_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_feature_acceptance(FeatureAcceptanceRequest(**payload))
    return _json_safe(response.model_dump())


def record_hardware_acceptance_tool(payload: dict[str, Any]) -> dict[str, Any]:
    project_root = Path(str(payload["project_root"]))
    workspace = GovernanceWorkspace(project_root)
    hardware_results = normalize_hardware_results(dict(payload.get("hardware_results") or {}))
    release_gate = FormalSupportGate().evaluate(hardware_results)
    existing = load_existing_hardware_acceptance(project_root)
    artifact_path = workspace.write_hardware_acceptance(
        {
            "schema_version": str(payload.get("schema_version", "1")),
            "hardware_results": hardware_results,
            "updated_by": str(payload["updated_by"]) if payload.get("updated_by") not in (None, "") else None,
            "notes": [str(note) for note in payload.get("notes", [])],
            "evidence_sources": list(existing.get("evidence_sources", [])),
            "release_gate": release_gate,
        }
    )
    return _json_safe(
        {
            "schema_version": str(payload.get("schema_version", "1")),
            "hardware_results": hardware_results,
            "updated_by": str(payload["updated_by"]) if payload.get("updated_by") not in (None, "") else None,
            "notes": [str(note) for note in payload.get("notes", [])],
            "release_gate": release_gate,
            "artifact_path": artifact_path,
        }
    )


def record_hardware_acceptance_from_report_tool(payload: dict[str, Any]) -> dict[str, Any]:
    return _json_safe(
        promote_report_to_hardware_acceptance(
            project_root=Path(str(payload["project_root"])),
            report_path=Path(str(payload["report_path"])),
            updated_by=str(payload["updated_by"]) if payload.get("updated_by") not in (None, "") else "unknown",
            notes=[str(note) for note in payload.get("notes", [])],
            schema_version=str(payload.get("schema_version", "1")),
        )
    )


def run_bootstrap_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_bootstrap(BootstrapRequest(**payload))
    return _json_safe(response.model_dump())


def run_change_contract_tool(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = _inject_acceptance_target_from_feature_context(
        dict(payload),
        project_root=payload.get("project_root"),
    )
    response = run_change_contract(ChangeContractRequest(**normalized))
    return _json_safe(response.model_dump())


def run_feature_intake_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_feature_intake(FeatureIntakeRequest(**payload))
    output = _json_safe(response.model_dump())
    project_root = payload.get("project_root")
    if project_root is not None:
        GovernanceWorkspace(Path(str(project_root))).write_feature_context(output)
    return output


def run_bootstrap_and_intake_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_bootstrap_and_intake(BootstrapRequest(**payload))
    return _json_safe(response)


def run_bootstrap_and_intake_and_plan_tool(payload: dict[str, Any]) -> dict[str, Any]:
    project_root = payload["project_root"]
    response = run_bootstrap_intake_and_plan_loop(
        BootstrapRequest(project_root=project_root),
        runtime_inputs=dict(payload.get("runtime_inputs") or {}),
        records_dir=payload.get("records_dir"),
        locks_dir=payload.get("locks_dir"),
        target_id=payload.get("target_id"),
        governance_mode=str(payload.get("governance_mode", "full_auto")),
        execution_mode=str(payload.get("execution_mode", "dry_run")),
        approval_granted=bool(payload.get("approval_granted", False)),
        requested_real_stages=list(payload.get("requested_real_stages") or []),
        stage_approvals=dict(payload.get("stage_approvals") or {}),
        runner_backend=str(payload.get("runner_backend", "recording")),
    )
    return _json_safe(response)


def plan_variant_execution_tool(payload: dict[str, Any]) -> dict[str, Any]:
    request = VariantExecutionRequest(**payload)
    response = plan_variant_execution(request)
    if response.verification_contract is None and request.verification_contract is not None:
        response = response.model_copy(update={"verification_contract": request.verification_contract})
    return _json_safe(response.model_dump())


def run_loop_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_loop(LoopRequest(**payload))
    return _json_safe(response.model_dump())


def run_oracle_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_oracle(OracleRequest(**payload))
    return _json_safe(response.model_dump())


def run_diagnosis_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_diagnosis(DiagnosisRequest(**payload))
    return _json_safe(response.model_dump())


def run_repair_tool(payload: dict[str, Any]) -> dict[str, Any]:
    response = run_repair(RepairRequest(**payload))
    return _json_safe(response.model_dump())
