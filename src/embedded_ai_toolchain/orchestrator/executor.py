import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from embedded_ai_toolchain.adapters.base import AdapterBundle, StepResult
from embedded_ai_toolchain.contracts.baseline import BaselineRecord
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult, DiagnosisService
from embedded_ai_toolchain.domain.models import AIExecutionManifest, OracleDefinition, ToolchainManifest
from embedded_ai_toolchain.generation.service import GenerationService
from embedded_ai_toolchain.governor.service import GovernorService
from embedded_ai_toolchain.orchestrator.state_machine import PipelineStateMachine
from embedded_ai_toolchain.orchestrator.runtime_agents import RuntimeAgentProjector
from embedded_ai_toolchain.oracle.service import OracleService
from embedded_ai_toolchain.policy.engine import PolicyEngine
from embedded_ai_toolchain.contracts.rollback import RollbackRecord
from embedded_ai_toolchain.repair.service import RepairDecision, RepairPolicy, RepairResult, RepairService
from embedded_ai_toolchain.repair.patch_planner import PatchPlanner
from embedded_ai_toolchain.review.service import ReviewService
from embedded_ai_toolchain.runtime.baseline_store import BaselineStore
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace
from embedded_ai_toolchain.runtime.lock_store import FileLockStore
from embedded_ai_toolchain.runtime.manifest_service import ManifestService
from embedded_ai_toolchain.runtime.rollback_store import RollbackStore
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter
from embedded_ai_toolchain.runtime.workspace_snapshot import WorkspaceSnapshotStore
from embedded_ai_toolchain.safety.recovery_service import RecoveryService


@dataclass(slots=True)
class ExecutionResult:
    final_state: str
    requires_approval: bool = False
    approval_reason: str | None = None
    next_action: str = "complete"
    run_record_path: Path | None = None
    recovery: dict[str, object] | None = None


class LoopExecutor:
    def __init__(
        self,
        adapters: AdapterBundle,
        policy_engine: PolicyEngine | None = None,
        run_record_writer: RunRecordWriter | None = None,
        diagnosis_service: DiagnosisService | None = None,
        repair_service: RepairService | None = None,
        repair_policy: RepairPolicy | dict[str, int | list[str]] | None = None,
        lock_store: FileLockStore | None = None,
        toolchain_manifest: ToolchainManifest | None = None,
        oracle_definition: OracleDefinition | None = None,
        ai_execution_manifest: AIExecutionManifest | None = None,
        state_machine: PipelineStateMachine | None = None,
        governance_mode: str = "full_auto",
        policy_action: str = "execute_loop",
        oracle_changed: bool = False,
        oracle_require_approval: bool = False,
        approval_granted: bool = False,
        change_contract: dict | None = None,
        generated_change_record: dict | None = None,
    ) -> None:
        self.adapters = adapters
        self.policy_engine = policy_engine
        self.run_record_writer = run_record_writer
        self.generation_service = GenerationService()
        self.review_service = ReviewService()
        self.governor_service = GovernorService()
        self.diagnosis_service = diagnosis_service or DiagnosisService()
        self.repair_service = repair_service or RepairService()
        self.state_machine = state_machine or PipelineStateMachine()
        self.lock_store = lock_store
        self.toolchain_manifest = toolchain_manifest
        self.oracle_definition = oracle_definition
        self.ai_execution_manifest = ai_execution_manifest
        self.governance_mode = governance_mode
        self.policy_action = policy_action
        self.oracle_changed = oracle_changed
        self.oracle_require_approval = oracle_require_approval
        self.approval_granted = approval_granted
        self.change_contract = change_contract
        self.generated_change_record = generated_change_record
        if repair_policy is None:
            self.repair_policy = RepairPolicy(max_repair_cycles=1, allowed_scope=["build_config"])
        elif isinstance(repair_policy, dict):
            self.repair_policy = RepairPolicy(
                max_repair_cycles=int(repair_policy["max_repair_cycles"]),
                allowed_scope=list(repair_policy["allowed_scope"]),
            )
        else:
            self.repair_policy = repair_policy
        self.manifest_service = ManifestService()
        self.runtime_agent_projector = RuntimeAgentProjector()
        self.recovery_service = RecoveryService()
        self.oracle_service = OracleService()

    @staticmethod
    def _as_dict(payload: object) -> dict[str, object]:
        if hasattr(payload, "model_dump"):
            return payload.model_dump()
        return dict(payload) if isinstance(payload, dict) else {}

    def _baseline_store(self) -> BaselineStore | None:
        if self.run_record_writer is None:
            return None
        return BaselineStore(self.run_record_writer.root.parent / "baselines")

    def _governance_workspace(self) -> GovernanceWorkspace | None:
        if self.run_record_writer is None:
            return None
        return GovernanceWorkspace(self.run_record_writer.root.parent)

    def _append_timeline(self, timeline: list[dict[str, str | bool]], state: str, result: StepResult) -> None:
        timeline.append(
            {
                "state": state,
                "ok": result.ok,
                "detail": result.detail,
            }
        )

    def _build_review_artifact_payload(
        self,
        *,
        review_artifact_path: Path,
        generation_record: dict[str, object],
        review_record: dict[str, object],
        governor_record: dict[str, object],
        change_contract: dict[str, object] | None,
        generated_change_record: dict[str, object] | None,
    ) -> dict[str, object]:
        contract_payload = change_contract or {}
        return {
            "schema_version": "2",
            "batch": {
                "batch_id": contract_payload.get("batch_id"),
                "goal": contract_payload.get("goal"),
                "batch_goal": contract_payload.get("batch_goal"),
                "risk_level": contract_payload.get("risk_level"),
            },
            "contract": {
                "allowed_files": contract_payload.get("allowed_files", []),
                "change_intent_by_file": contract_payload.get("change_intent_by_file", {}),
                "acceptance_target": contract_payload.get("acceptance_target", {}),
                "constraints": contract_payload.get("constraints", []),
                "stop_conditions": contract_payload.get("stop_conditions", []),
            },
            "generation": {
                "feature_goal": generation_record.get("feature_goal"),
                "batch_goal": generation_record.get("batch_goal"),
                "architecture_profile": generation_record.get("architecture_profile", {}),
                "coding_rules": generation_record.get("coding_rules", []),
                "generation_packet": generation_record.get("generation_packet", {}),
                "review_packet": generation_record.get("review_packet", {}),
                "forbidden_targets": generation_record.get("forbidden_targets", []),
                "required_workflow_artifacts": generation_record.get("required_workflow_artifacts", []),
            },
            "inputs": {
                "generation": generation_record,
                "change_contract": contract_payload,
                "generated_change_record": generated_change_record or {},
            },
            "checks": {
                "rule_hits": review_record.get("rule_hits", []),
                "must_fix": review_record.get("must_fix", []),
                "violations": governor_record.get("violations", []),
            },
            "decisions": {
                "review_passed": review_record.get("passed"),
                "governor_passed": governor_record.get("passed"),
                "risk_level": review_record.get("risk_level"),
                "blocking_reason": governor_record.get("blocking_reason"),
            },
            "handoff": {
                "next_stage": "build" if review_record.get("passed") and governor_record.get("passed") else "blocked",
                "requires_manual_approval": bool(generation_record.get("manual_approval_granted") is False and governor_record.get("blocking_reason")),
            },
            "outputs": {
                "artifact_path": str(review_artifact_path),
            },
            "review": review_record,
            "governor": governor_record,
        }

    def _run_main_sequence(
        self,
        timeline: list[dict[str, str | bool]],
    ) -> tuple[str, DiagnosisResult | None, RepairResult | None, int, bool]:
        last_diagnosis: DiagnosisResult | None = None
        last_repair: RepairResult | None = None
        repair_cycles = 0
        budget_exhausted = False
        current_state = "review"

        while True:
            if current_state == "review":
                result = self.adapters.review()
                self._append_timeline(timeline, "review", result)
                outcome = "passed" if result.ok else "failed"
                current_state = self.state_machine.next_state("review", outcome)
                if current_state == "terminate":
                    return ("failed" if not result.ok else current_state), last_diagnosis, last_repair, repair_cycles, budget_exhausted
                continue

            if current_state == "build":
                result = self.adapters.build()
                self._append_timeline(timeline, "build", result)
                outcome = "passed" if result.ok else "failed"
                current_state = self.state_machine.next_state("build", outcome)
                if current_state == "terminate":
                    return ("failed" if not result.ok else current_state), last_diagnosis, last_repair, repair_cycles, budget_exhausted
                continue

            if current_state == "flash":
                result = self.adapters.flash()
                self._append_timeline(timeline, "flash", result)
                outcome = "passed" if result.ok else "failed"
                current_state = self.state_machine.next_state("flash", outcome)
                if current_state == "terminate":
                    return ("failed" if not result.ok else current_state), last_diagnosis, last_repair, repair_cycles, budget_exhausted
                continue

            if current_state == "verify":
                verify = self.adapters.verify()
                self._append_timeline(timeline, "verify", verify)
                outcome = "passed" if verify.ok else "failed"
                current_state = self.state_machine.next_state("verify", outcome)
                if current_state == "terminate":
                    return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted
                continue

            if current_state == "diagnose":
                diagnosis = self.diagnosis_service.diagnose(
                    timeline,
                    self._diagnosis_verify_result(timeline),
                )
                if self.generated_change_record and hasattr(diagnosis, "model_copy"):
                    diagnosis = diagnosis.model_copy(
                        update={
                            "evidence_patch_hunks": list(self.generated_change_record.get("patch_hunks", [])),
                        }
                    )
                acceptance_contract = {}
                if isinstance(self.change_contract, dict):
                    acceptance_contract = dict(self.change_contract.get("acceptance_target") or {})
                if acceptance_contract and hasattr(diagnosis, "model_copy"):
                    diagnosis = diagnosis.model_copy(
                        update={
                            "acceptance_contract": acceptance_contract,
                        }
                    )
                last_diagnosis = diagnosis
                if not diagnosis.ok:
                    current_state = self.state_machine.next_state("diagnose", "blocked")
                    return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted
                if diagnosis.requires_user_intervention or not diagnosis.auto_repair_allowed:
                    current_state = self.state_machine.next_state("diagnose", "blocked")
                    return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted

                decision = self.repair_policy.decide(repair_cycles, diagnosis)
                if not decision.allowed:
                    budget_exhausted = decision.budget_exhausted
                    current_state = self.state_machine.next_state("diagnose", "blocked")
                    return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted

                current_state = self.state_machine.next_state("diagnose", "ready")
                continue

            if current_state == "repair":
                assert last_diagnosis is not None
                decision = self.repair_policy.decide(repair_cycles, last_diagnosis)
                repair = self.repair_service.repair(last_diagnosis, decision)
                self._append_timeline(
                    timeline,
                    "repair",
                    StepResult(ok=repair.ok, detail=repair.summary),
                )
                last_repair = repair
                if not repair.ok:
                    current_state = self.state_machine.next_state("repair", "failed")
                    return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted

                repair_cycles += 1
                current_state = self.state_machine.next_state("repair", "done")
                continue

            return current_state, last_diagnosis, last_repair, repair_cycles, budget_exhausted

    def _write_run_record(
        self,
        final_state: str,
        cold_start: bool,
        requires_approval: bool,
        timeline: list[dict[str, str | bool]] | None = None,
        baseline: dict[str, bool | str | None] | None = None,
        diagnosis: dict[str, bool | str | None] | None = None,
        repair: dict[str, bool | str | None] | None = None,
        repair_policy: dict[str, int | bool | list[str]] | None = None,
        lock: dict[str, str | bool | None] | None = None,
        toolchain_manifest: dict | None = None,
        oracle_definition: dict | None = None,
        oracle_governance: dict | None = None,
        ai_execution_manifest: dict | None = None,
        change_contract: dict | None = None,
        generated_change_record: dict | None = None,
        execution_plan: dict | None = None,
        execution_trace: list[dict] | None = None,
        stage_execution: dict[str, str] | None = None,
        generation: dict | None = None,
        review: dict | None = None,
        governor: dict | None = None,
        build_error: dict | None = None,
        flash_error: dict | None = None,
        verify_error: dict | None = None,
        timeline_meta: dict | None = None,
        evidence: dict | None = None,
        repair_attempts: list[dict] | None = None,
        workspace_snapshot: dict | None = None,
        runtime_agents: list[dict[str, str]] | None = None,
        supervision_chain: list[str] | None = None,
        hardware_acceptance: dict | None = None,
        closure_status: dict | None = None,
        recovery: dict[str, object] | None = None,
    ) -> Path | None:
        if self.run_record_writer is None:
            return None

        return self.run_record_writer.write(
            run_id=uuid4().hex,
            payload={
                "final_state": final_state,
                "cold_start": cold_start,
                "requires_approval": requires_approval,
                "timeline": timeline or [],
                "baseline": baseline or {"attempted": False, "established": False, "detail": None},
                "diagnosis": diagnosis or {"attempted": False, "ok": None, "detail": None},
                "repair": repair or {"attempted": False, "ok": None, "detail": None},
                "repair_policy": repair_policy
                or {
                    "max_repair_cycles": self.repair_policy.max_repair_cycles,
                    "allowed_scope": list(self.repair_policy.allowed_scope),
                    "repair_cycle_count": 0,
                    "budget_exhausted": False,
                },
                "lock": lock or {"target_id": None, "acquired": False},
                "toolchain_manifest": toolchain_manifest,
                "oracle_definition": oracle_definition,
                "oracle_governance": oracle_governance,
                "ai_execution_manifest": ai_execution_manifest,
                "change_contract": change_contract,
                "generated_change_record": generated_change_record,
                "execution_plan": execution_plan,
                "execution_trace": execution_trace or [],
                "stage_execution": stage_execution,
                "generation": generation or {"attempted": False},
                "review": review or {"attempted": False},
                "governor": governor or {"attempted": False},
                "build_error": build_error,
                "flash_error": flash_error,
                "verify_error": verify_error,
                "timeline_meta": timeline_meta or {"started_at": "", "finished_at": ""},
                "evidence": evidence or {"raw_paths": [], "summaries": []},
                "repair_attempts": repair_attempts or [],
                "workspace_snapshot": workspace_snapshot,
                "runtime_agents": runtime_agents or [],
                "supervision_chain": supervision_chain or [],
                "hardware_acceptance": hardware_acceptance,
                "closure_status": closure_status,
                "recovery": recovery or {},
            },
        )

    def _collect_execution_trace(self) -> list[dict]:
        execution_trace_record = getattr(self, "execution_trace_record", [])
        if execution_trace_record:
            return execution_trace_record
        adapter_trace = getattr(self.adapters, "execution_trace", None)
        if callable(adapter_trace):
            return adapter_trace()
        return []

    def _collect_error_summary(self) -> dict | None:
        adapter_error = getattr(self.adapters, "error_summary", None)
        if callable(adapter_error):
            return adapter_error()
        return None

    def _collect_stage_execution(self) -> dict[str, str] | None:
        stage_execution_record = getattr(self, "stage_execution_record", None)
        if stage_execution_record is not None:
            return dict(stage_execution_record)
        adapter_stage_execution = getattr(self.adapters, "execution_policy", None)
        if callable(adapter_stage_execution):
            return adapter_stage_execution()
        return None

    def _diagnosis_verify_result(self, timeline: list[dict[str, str | bool]]) -> StepResult:
        fallback_detail = str(timeline[-1]["detail"]) if timeline else "verification failed"
        detail = fallback_detail
        error_summary = self._collect_error_summary() or {}
        verify_error = error_summary.get("verify")
        if isinstance(verify_error, dict):
            preferred_detail = verify_error.get("detail")
            if isinstance(preferred_detail, str) and preferred_detail.strip():
                detail = preferred_detail
            else:
                for key in ("serial", "tcp"):
                    stage_error = verify_error.get(key)
                    if not isinstance(stage_error, dict):
                        continue
                    for field in ("stderr", "stdout"):
                        value = stage_error.get(field)
                        if isinstance(value, str) and value.strip():
                            detail = value
                            break
                    if detail != fallback_detail:
                        break
        return StepResult(
            ok=bool(timeline[-1]["ok"]) if timeline else False,
            detail=detail,
        )

    def run(self, cold_start: bool = False, target_id: str | None = None) -> ExecutionResult:
        started_at = datetime.now(UTC).isoformat()
        timeline: list[dict[str, str | bool]] = []
        repair_attempt_records: list[dict[str, object]] = []
        workspace_snapshot_record: dict[str, str] | None = None
        baseline_record: dict[str, bool | str | None] = {
            "attempted": False,
            "established": False,
            "detail": None,
        }
        diagnosis_record: dict[str, bool | str | None] = {
            "attempted": False,
            "ok": None,
            "detail": None,
        }
        repair_record: dict[str, bool | str | None] = {
            "attempted": False,
            "ok": None,
            "detail": None,
        }
        repair_policy_record: dict[str, int | bool | list[str]] = {
            "max_repair_cycles": self.repair_policy.max_repair_cycles,
            "allowed_scope": list(self.repair_policy.allowed_scope),
            "repair_cycle_count": 0,
            "budget_exhausted": False,
        }
        generation_record_raw = self.generation_service.generate(
            change_contract=self.change_contract,
        )
        try:
            review_record_raw = self.review_service.review(
                generated_change=self._as_dict(generation_record_raw),
                change_contract=self.change_contract,
                generated_change_record=self.generated_change_record,
            )
        except TypeError as exc:
            if "generated_change" not in str(exc) and "generated_change_record" not in str(exc):
                raise
            review_record_raw = self.review_service.review()
        governance_workspace = self._governance_workspace()
        if governance_workspace is not None:
            review_artifact_path = governance_workspace.write_review_artifact(
                f"review-{uuid4().hex}",
                self._build_review_artifact_payload(
                    review_artifact_path=governance_workspace.contracts_root / "pending.json",
                    generation_record=self._as_dict(generation_record_raw),
                    review_record=self._as_dict(review_record_raw),
                    governor_record={},
                    change_contract=self.change_contract,
                    generated_change_record=self.generated_change_record,
                ),
            )
            if isinstance(review_record_raw, dict):
                review_record_raw["artifact_path"] = str(review_artifact_path)
        generation_record: dict[str, object] = self._as_dict(generation_record_raw)
        review_record: dict[str, object] = self._as_dict(review_record_raw)
        governor_record_raw = self.governor_service.govern(
            review=review_record_raw,
            generation=generation_record_raw,
            change_contract=self.change_contract,
        )
        governor_record: dict[str, object] = self._as_dict(governor_record_raw)
        if governance_workspace is not None and review_record.get("artifact_path"):
            review_artifact = Path(str(review_record["artifact_path"]))
            review_artifact.write_text(
                json.dumps(
                    self._build_review_artifact_payload(
                        review_artifact_path=review_artifact,
                        generation_record=generation_record,
                        review_record=review_record,
                        governor_record=governor_record,
                        change_contract=self.change_contract,
                        generated_change_record=self.generated_change_record,
                    ),
                    indent=2,
                ),
                encoding="utf-8",
            )
        toolchain_manifest_record = self.toolchain_manifest.model_dump() if self.toolchain_manifest is not None else None
        oracle_definition_record = self.oracle_definition.model_dump() if self.oracle_definition is not None else None
        oracle_governance_record = self.oracle_service.evaluate_governance(
            changed=self.oracle_changed,
            require_approval=self.oracle_require_approval,
        ).model_dump()
        ai_execution_manifest_record = self.ai_execution_manifest.model_dump() if self.ai_execution_manifest is not None else None
        change_contract_record = dict(self.change_contract) if isinstance(self.change_contract, dict) else self.change_contract
        execution_plan_record = getattr(self, "execution_plan_record", None)
        if execution_plan_record is None:
            execution_plan_record = getattr(self.adapters, "execution_plan", None)
            if callable(execution_plan_record):
                execution_plan_record = execution_plan_record()
        lock_record: dict[str, str | bool | None] = {"target_id": target_id, "acquired": False}
        lock_acquired = False
        failure_state: str | None = None

        if target_id is not None and self.lock_store is not None:
            lock_acquired = self.lock_store.acquire(target_id)
            lock_record = {"target_id": target_id, "acquired": lock_acquired}
            if not lock_acquired:
                run_record_path = self._write_run_record(
                    "blocked",
                    cold_start=cold_start,
                    requires_approval=False,
                    timeline=timeline,
                    baseline=baseline_record,
                    diagnosis=diagnosis_record,
                    repair=repair_record,
                    repair_policy=repair_policy_record,
                    lock=lock_record,
                    toolchain_manifest=toolchain_manifest_record,
                    oracle_definition=oracle_definition_record,
                    oracle_governance=oracle_governance_record,
                    ai_execution_manifest=ai_execution_manifest_record,
                    change_contract=change_contract_record,
                    generated_change_record=self.generated_change_record,
                    execution_plan=execution_plan_record,
                    execution_trace=self._collect_execution_trace(),
                    stage_execution=self._collect_stage_execution(),
                    generation=generation_record,
                    review=review_record,
                    governor=governor_record,
                    build_error=(self._collect_error_summary() or {}).get("build"),
                    flash_error=(self._collect_error_summary() or {}).get("flash"),
                    verify_error=(self._collect_error_summary() or {}).get("verify"),
                    timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                    evidence={"raw_paths": [], "summaries": []},
                    repair_attempts=repair_attempt_records,
                    workspace_snapshot=workspace_snapshot_record,
                )
                return ExecutionResult("blocked", next_action="resolve_target_lock", run_record_path=run_record_path)

        try:
            if review_record.get("attempted") and review_record.get("passed") is False:
                run_record_path = self._write_run_record(
                    "blocked",
                    cold_start=cold_start,
                    requires_approval=False,
                    timeline=timeline,
                    baseline=baseline_record,
                    diagnosis=diagnosis_record,
                    repair=repair_record,
                    repair_policy=repair_policy_record,
                    lock=lock_record,
                    toolchain_manifest=toolchain_manifest_record,
                    oracle_definition=oracle_definition_record,
                    oracle_governance=oracle_governance_record,
                    ai_execution_manifest=ai_execution_manifest_record,
                    change_contract=change_contract_record,
                    generated_change_record=self.generated_change_record,
                    execution_plan=execution_plan_record,
                    execution_trace=self._collect_execution_trace(),
                    stage_execution=self._collect_stage_execution(),
                    generation=generation_record,
                    review=review_record,
                    governor=governor_record,
                    build_error=(self._collect_error_summary() or {}).get("build"),
                    flash_error=(self._collect_error_summary() or {}).get("flash"),
                    verify_error=(self._collect_error_summary() or {}).get("verify"),
                    timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                    evidence={"raw_paths": [], "summaries": []},
                    repair_attempts=repair_attempt_records,
                    workspace_snapshot=workspace_snapshot_record,
                )
                return ExecutionResult("blocked", next_action="resolve_review_findings", run_record_path=run_record_path)

            if governor_record.get("attempted") and governor_record.get("passed") is False:
                run_record_path = self._write_run_record(
                    "blocked",
                    cold_start=cold_start,
                    requires_approval=False,
                    timeline=timeline,
                    baseline=baseline_record,
                    diagnosis=diagnosis_record,
                    repair=repair_record,
                    repair_policy=repair_policy_record,
                    lock=lock_record,
                    toolchain_manifest=toolchain_manifest_record,
                    oracle_definition=oracle_definition_record,
                    oracle_governance=oracle_governance_record,
                    ai_execution_manifest=ai_execution_manifest_record,
                    generated_change_record=self.generated_change_record,
                    execution_plan=execution_plan_record,
                    execution_trace=self._collect_execution_trace(),
                    stage_execution=self._collect_stage_execution(),
                    generation=generation_record,
                    review=review_record,
                    governor=governor_record,
                    build_error=(self._collect_error_summary() or {}).get("build"),
                    flash_error=(self._collect_error_summary() or {}).get("flash"),
                    verify_error=(self._collect_error_summary() or {}).get("verify"),
                    timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                    evidence={"raw_paths": [], "summaries": []},
                    repair_attempts=repair_attempt_records,
                    workspace_snapshot=workspace_snapshot_record,
                )
                return ExecutionResult("blocked", next_action="resolve_governor_violation", run_record_path=run_record_path)

            if cold_start:
                baseline = self.adapters.establish_baseline()
                baseline_record = {
                    "attempted": True,
                    "established": baseline.ok,
                    "detail": baseline.detail,
                }
                if baseline.ok:
                    baseline_id = uuid4().hex
                    toolchain_payload = toolchain_manifest_record or {}
                    ai_payload = ai_execution_manifest_record or {}
                    toolchain_fingerprint = self.manifest_service.fingerprint(toolchain_payload)
                    ai_fingerprint = self.manifest_service.fingerprint(ai_payload)
                    baseline_record.update(
                        {
                            "baseline_id": baseline_id,
                            "toolchain_fingerprint": toolchain_fingerprint,
                            "ai_fingerprint": ai_fingerprint,
                        }
                    )
                    store = self._baseline_store()
                    if store is not None:
                        store.write(
                            BaselineRecord(
                                schema_version="1.0",
                                baseline_id=baseline_id,
                                project_name=(toolchain_payload.get("toolchain_name") or "unknown"),
                                oracle_version=(oracle_definition_record or {}).get("oracle_version", "unknown"),
                                toolchain_fingerprint=toolchain_fingerprint,
                                ai_fingerprint=ai_fingerprint,
                                established_from_cold_start=True,
                            )
                        )
                self._append_timeline(timeline, "baseline", baseline)
                if not baseline.ok:
                    run_record_path = self._write_run_record(
                        "pending_baseline",
                        cold_start=True,
                        requires_approval=False,
                        timeline=timeline,
                        baseline=baseline_record,
                        diagnosis=diagnosis_record,
                        repair=repair_record,
                        repair_policy=repair_policy_record,
                        lock=lock_record,
                        toolchain_manifest=toolchain_manifest_record,
                        oracle_definition=oracle_definition_record,
                        oracle_governance=oracle_governance_record,
                        ai_execution_manifest=ai_execution_manifest_record,
                        change_contract=change_contract_record,
                        generated_change_record=self.generated_change_record,
                        execution_plan=execution_plan_record,
                        execution_trace=self._collect_execution_trace(),
                        stage_execution=self._collect_stage_execution(),
                        generation=generation_record,
                        review=review_record,
                        governor=governor_record,
                        build_error=(self._collect_error_summary() or {}).get("build"),
                        flash_error=(self._collect_error_summary() or {}).get("flash"),
                        verify_error=(self._collect_error_summary() or {}).get("verify"),
                        timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                        evidence={"raw_paths": [], "summaries": []},
                        repair_attempts=repair_attempt_records,
                        workspace_snapshot=workspace_snapshot_record,
                    )
                    return ExecutionResult("pending_baseline", next_action="establish_baseline", run_record_path=run_record_path)

            if oracle_governance_record["requires_baseline_reconfirmation"]:
                run_record_path = self._write_run_record(
                    "pending_baseline",
                    cold_start=cold_start,
                    requires_approval=False,
                    timeline=timeline,
                    baseline=baseline_record,
                    diagnosis=diagnosis_record,
                    repair=repair_record,
                    repair_policy=repair_policy_record,
                    lock=lock_record,
                    toolchain_manifest=toolchain_manifest_record,
                    oracle_definition=oracle_definition_record,
                    oracle_governance=oracle_governance_record,
                    ai_execution_manifest=ai_execution_manifest_record,
                    change_contract=change_contract_record,
                    generated_change_record=self.generated_change_record,
                    execution_plan=execution_plan_record,
                    execution_trace=self._collect_execution_trace(),
                    stage_execution=self._collect_stage_execution(),
                    generation=generation_record,
                    review=review_record,
                    governor=governor_record,
                    build_error=(self._collect_error_summary() or {}).get("build"),
                    flash_error=(self._collect_error_summary() or {}).get("flash"),
                    verify_error=(self._collect_error_summary() or {}).get("verify"),
                    timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                    evidence={"raw_paths": [], "summaries": []},
                    repair_attempts=repair_attempt_records,
                    workspace_snapshot=workspace_snapshot_record,
                )
                return ExecutionResult("pending_baseline", next_action="reconfirm_baseline", run_record_path=run_record_path)

            requires_approval = False
            if self.policy_engine is not None:
                decision = self.policy_engine.allow_action(
                    action=self.policy_action,
                    scenario_rules={},
                    capability_rules={},
                    governance_rules={
                        "mode": self.governance_mode,
                        "approval_granted": self.approval_granted,
                    },
                )
                requires_approval = decision.requires_approval
                if not decision.allowed:
                    run_record_path = self._write_run_record(
                        "blocked",
                        cold_start=cold_start,
                        requires_approval=requires_approval,
                        timeline=timeline,
                        baseline=baseline_record,
                        diagnosis=diagnosis_record,
                        repair=repair_record,
                        repair_policy=repair_policy_record,
                        lock=lock_record,
                        toolchain_manifest=toolchain_manifest_record,
                        oracle_definition=oracle_definition_record,
                        oracle_governance=oracle_governance_record,
                        ai_execution_manifest=ai_execution_manifest_record,
                        change_contract=change_contract_record,
                        generated_change_record=self.generated_change_record,
                        execution_plan=execution_plan_record,
                        execution_trace=self._collect_execution_trace(),
                        stage_execution=self._collect_stage_execution(),
                        generation=generation_record,
                        review=review_record,
                        governor=governor_record,
                        build_error=(self._collect_error_summary() or {}).get("build"),
                        flash_error=(self._collect_error_summary() or {}).get("flash"),
                        verify_error=(self._collect_error_summary() or {}).get("verify"),
                        timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                        evidence={"raw_paths": [], "summaries": []},
                        repair_attempts=repair_attempt_records,
                        workspace_snapshot=workspace_snapshot_record,
                    )
                    return ExecutionResult("blocked", next_action="review_policy_block", run_record_path=run_record_path)
                if requires_approval:
                    run_record_path = self._write_run_record(
                        "awaiting_approval",
                        cold_start=cold_start,
                        requires_approval=True,
                        timeline=timeline,
                        baseline=baseline_record,
                        diagnosis=diagnosis_record,
                        repair=repair_record,
                        repair_policy=repair_policy_record,
                        lock=lock_record,
                        toolchain_manifest=toolchain_manifest_record,
                        oracle_definition=oracle_definition_record,
                        oracle_governance=oracle_governance_record,
                        ai_execution_manifest=ai_execution_manifest_record,
                        change_contract=change_contract_record,
                        generated_change_record=self.generated_change_record,
                        execution_plan=execution_plan_record,
                        execution_trace=self._collect_execution_trace(),
                        stage_execution=self._collect_stage_execution(),
                        generation=generation_record,
                        review=review_record,
                        governor=governor_record,
                        build_error=(self._collect_error_summary() or {}).get("build"),
                        flash_error=(self._collect_error_summary() or {}).get("flash"),
                        verify_error=(self._collect_error_summary() or {}).get("verify"),
                        timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                        evidence={"raw_paths": [], "summaries": []},
                        repair_attempts=repair_attempt_records,
                        workspace_snapshot=workspace_snapshot_record,
                    )
                    return ExecutionResult(
                        "awaiting_approval",
                        requires_approval=True,
                        approval_reason=decision.reason,
                        next_action="await_user_approval",
                        run_record_path=run_record_path,
                    )

            final_state, diagnosis, repair, repair_cycle_count, budget_exhausted = self._run_main_sequence(timeline)
            if final_state == "failed" and timeline:
                failure_state = str(timeline[-1]["state"])
            repair_policy_record = {
                "max_repair_cycles": self.repair_policy.max_repair_cycles,
                "allowed_scope": list(self.repair_policy.allowed_scope),
                "repair_cycle_count": repair_cycle_count,
                "budget_exhausted": budget_exhausted,
            }
            if diagnosis is not None:
                diagnosis_record = {
                    "attempted": True,
                    "ok": diagnosis.ok,
                    "detail": diagnosis.summary,
                    "category": diagnosis.category,
                    "pipeline_stage": diagnosis.pipeline_stage,
                    "technical_category": diagnosis.technical_category,
                    "auto_repair_allowed": diagnosis.auto_repair_allowed,
                    "requires_user_intervention": diagnosis.requires_user_intervention,
                    "intervention_type": diagnosis.intervention_type,
                    "acceptance_contract": dict(getattr(diagnosis, "acceptance_contract", {}) or {}),
                }
            if repair is not None:
                if workspace_snapshot_record is None and self.run_record_writer is not None:
                    snapshot_id = uuid4().hex
                    snapshot_store = WorkspaceSnapshotStore(self.run_record_writer.root.parent / "snapshots")
                    snapshot_path = snapshot_store.write(
                        snapshot_id,
                        {
                            "reason": "pre_repair_snapshot",
                            "repair_cycle": repair_cycle_count,
                        },
                    )
                    workspace_snapshot_record = {
                        "snapshot_id": snapshot_id,
                        "path": str(snapshot_path),
                    }
                repair_record = {
                    "attempted": True,
                    "ok": repair.ok,
                    "detail": repair.summary,
                }
                effective_patch_plan = repair.patch_plan
                if effective_patch_plan is None and diagnosis is not None:
                    effective_patch_plan = PatchPlanner().build(
                        diagnosis,
                        repair.applied_scope or list(self.repair_policy.allowed_scope),
                    )
                rolled_back = False
                rollback_record: RollbackRecord | None = None
                if not repair.ok and workspace_snapshot_record is not None and self.run_record_writer is not None:
                    rollback_id = uuid4().hex
                    rollback_store = RollbackStore(self.run_record_writer.root.parent / "rollbacks")
                    rollback_payload = RollbackRecord(
                        rollback_id=rollback_id,
                        snapshot_id=str(workspace_snapshot_record["snapshot_id"]),
                        triggered_by="repair_failure",
                        applied=True,
                        evidence_bindings=list(getattr(effective_patch_plan, "evidence_bindings", [])),
                    )
                    rollback_path = rollback_store.write(
                        rollback_id,
                        rollback_payload,
                    )
                    rollback_record = rollback_payload.model_copy(update={"path": str(rollback_path)})
                    rolled_back = True
                repair_attempt_records.append(
                    {
                        "cycle": repair_cycle_count,
                        "summary": repair.summary,
                        "rolled_back": rolled_back,
                        "patch_plan": effective_patch_plan.model_dump() if hasattr(effective_patch_plan, "model_dump") else None,
                        "stop_reason": repair.stop_reason,
                        "rollback": rollback_record.model_dump() if rollback_record is not None else None,
                    }
                )

            error_summary = self._collect_error_summary() or {}
            runtime_agent_records = self.runtime_agent_projector.project_runtime_agents(
                timeline,
                diagnosis_detail=diagnosis.summary if diagnosis is not None else None,
            )
            supervision_chain_record = self.runtime_agent_projector.project_supervision_chain(
                timeline,
                diagnosis_detail=diagnosis.summary if diagnosis is not None else None,
            )
            recovery_record: dict[str, object] | None = None
            if final_state in {"diagnose", "blocked", "repair"}:
                incident = self.recovery_service.infer_incident(
                    final_state=final_state,
                    diagnosis_category=diagnosis.category if diagnosis is not None else None,
                    technical_category=diagnosis.technical_category if diagnosis is not None else None,
                )
                recovery_record = self.recovery_service.plan(incident)
            elif final_state == "failed":
                failure_error = error_summary.get(failure_state or "")
                incident = self.recovery_service.infer_incident(
                    final_state=final_state,
                    diagnosis_category=diagnosis.category if diagnosis is not None else None,
                    technical_category=diagnosis.technical_category if diagnosis is not None else None,
                    failure_state=failure_state,
                    error_summary=failure_error,
                )
                recovery_record = self.recovery_service.plan(incident)
            run_record_path = self._write_run_record(
                final_state,
                cold_start=cold_start,
                requires_approval=requires_approval,
                timeline=timeline,
                baseline=baseline_record,
                diagnosis=diagnosis_record,
                repair=repair_record,
                repair_policy=repair_policy_record,
                lock=lock_record,
                toolchain_manifest=toolchain_manifest_record,
                oracle_definition=oracle_definition_record,
                oracle_governance=oracle_governance_record,
                ai_execution_manifest=ai_execution_manifest_record,
                change_contract=change_contract_record,
                generated_change_record=self.generated_change_record,
                execution_plan=execution_plan_record,
                execution_trace=self._collect_execution_trace(),
                stage_execution=self._collect_stage_execution(),
                generation=generation_record,
                review=review_record,
                governor=governor_record,
                build_error=error_summary.get("build"),
                flash_error=error_summary.get("flash"),
                verify_error=error_summary.get("verify"),
                timeline_meta={"started_at": started_at, "finished_at": datetime.now(UTC).isoformat()},
                evidence={"raw_paths": [], "summaries": []},
                repair_attempts=repair_attempt_records,
                workspace_snapshot=workspace_snapshot_record,
                runtime_agents=[item.model_dump() for item in runtime_agent_records],
                supervision_chain=supervision_chain_record.sequence,
                recovery=recovery_record,
            )
            if recovery_record is not None and bool(recovery_record.get("user_action_required")):
                next_action = str(recovery_record["action"])
            else:
                next_action = {
                    "terminate": "complete",
                    "diagnose": "inspect_diagnosis",
                    "repair": "review_repair_failure",
                    "failed": {
                        "build": "inspect_build_failure",
                        "flash": "inspect_flash_failure",
                    }.get(failure_state or "", "inspect_failure"),
                }.get(final_state, "inspect_state")
            return ExecutionResult(
                final_state,
                requires_approval=requires_approval,
                next_action=next_action,
                run_record_path=run_record_path,
                recovery=recovery_record,
            )
        finally:
            if lock_acquired and target_id is not None and self.lock_store is not None:
                self.lock_store.release(target_id)
