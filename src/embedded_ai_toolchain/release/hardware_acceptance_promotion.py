import json
from pathlib import Path

from embedded_ai_toolchain.bootstrap.detector import ProjectDetector
from embedded_ai_toolchain.release.formal_support_gate import FormalSupportGate
from embedded_ai_toolchain.release.hardware_acceptance import HardwareAcceptanceMatrix
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def hardware_acceptance_path(project_root: Path) -> Path:
    return project_root / ".embedded_ai" / "reports" / "hardware_acceptance_matrix.json"


def load_existing_hardware_acceptance(project_root: Path) -> dict[str, object]:
    path = hardware_acceptance_path(project_root)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def default_hardware_results() -> dict[str, bool]:
    return {target: False for target in HardwareAcceptanceMatrix().formal_targets()}


def normalize_hardware_results(payload: dict[str, object] | None) -> dict[str, bool]:
    source = dict(payload or {})
    return {
        target: bool(source.get(target, False))
        for target in HardwareAcceptanceMatrix().formal_targets()
    }


def infer_formal_target(project_root: Path) -> str | None:
    detection = ProjectDetector().detect(project_root)
    return HardwareAcceptanceMatrix().infer_formal_target(
        project_family=detection.project_family,
        chip_part_number=detection.chip_part_number,
        chip_name=detection.chip_name,
        scenario=detection.scenario,
    )


def report_is_real_execute_success(report_payload: dict[str, object]) -> bool:
    execution_plan = dict(report_payload.get("execution_plan") or {})
    stage_execution = dict(report_payload.get("stage_execution") or {})
    return (
        str(report_payload.get("final_state")) == "terminate"
        and str(execution_plan.get("adapter_mode")) == "real"
        and str(execution_plan.get("execution_mode")) == "execute"
        and stage_execution.get("build") == "execute"
        and stage_execution.get("flash") == "execute"
        and stage_execution.get("verify") == "execute"
    )


def promote_report_to_hardware_acceptance(
    *,
    project_root: Path,
    report_path: Path,
    updated_by: str,
    notes: list[str] | None = None,
    schema_version: str = "1",
) -> dict[str, object]:
    report_payload = json.loads(report_path.read_text(encoding="utf-8"))
    formal_target = infer_formal_target(project_root)
    if formal_target is None:
        return {
            "updated": False,
            "reason": "formal_target_unresolved",
            "formal_target": None,
            "artifact_path": str(hardware_acceptance_path(project_root)),
        }
    if not report_is_real_execute_success(report_payload):
        return {
            "updated": False,
            "reason": "report_not_real_execute_success",
            "formal_target": formal_target,
            "artifact_path": str(hardware_acceptance_path(project_root)),
        }

    workspace = GovernanceWorkspace(project_root)
    existing = load_existing_hardware_acceptance(project_root)
    merged_results = default_hardware_results()
    merged_results.update(normalize_hardware_results(dict(existing.get("hardware_results") or {})))
    merged_results[formal_target] = True
    release_gate = FormalSupportGate().evaluate(merged_results)
    evidence_sources = list(existing.get("evidence_sources", []))
    evidence_sources.append(
        {
            "type": "run_report",
            "path": str(report_path),
            "formal_target": formal_target,
        }
    )
    artifact_path = workspace.write_hardware_acceptance(
        {
            "schema_version": schema_version,
            "hardware_results": merged_results,
            "updated_by": updated_by,
            "notes": list(notes or []),
            "evidence_sources": evidence_sources,
            "release_gate": release_gate,
        }
    )
    return {
        "updated": True,
        "reason": None,
        "formal_target": formal_target,
        "hardware_results": merged_results,
        "release_gate": release_gate.model_dump() if hasattr(release_gate, "model_dump") else release_gate,
        "artifact_path": str(artifact_path),
    }
