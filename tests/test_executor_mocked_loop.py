from pathlib import Path
import subprocess

from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.adapters.command_runner import CommandRunner
from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
from embedded_ai_toolchain.cli import app
from embedded_ai_toolchain.diagnosis.service import DiagnosisResult
from embedded_ai_toolchain.domain.models import AIExecutionManifest, OracleDefinition, ToolchainManifest
from embedded_ai_toolchain.generation.service import GenerationService
from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from embedded_ai_toolchain.policy.engine import PolicyDecision
from embedded_ai_toolchain.repair.service import RepairDecision, RepairResult
from embedded_ai_toolchain.runtime.lock_store import FileLockStore
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


class StubPolicyEngine:
    def __init__(self, decision: PolicyDecision) -> None:
        self.decision = decision

    def allow_action(self, action: str, scenario_rules: dict[str, bool], capability_rules: dict[str, bool], governance_rules: dict[str, bool]) -> PolicyDecision:
        return self.decision


class RecordingStateMachine:
    def __init__(self) -> None:
        self.transitions: list[tuple[str, str]] = []
        self.mapping = {
            ("review", "passed"): "build",
            ("build", "passed"): "flash",
            ("flash", "passed"): "verify",
            ("verify", "passed"): "terminate",
            ("verify", "failed"): "diagnose",
            ("diagnose", "ready"): "repair",
            ("repair", "done"): "review",
        }

    def next_state(self, current_state: str, outcome: str) -> str:
        self.transitions.append((current_state, outcome))
        return self.mapping[(current_state, outcome)]


class CapturingRunRecordWriter(RunRecordWriter):
    def __init__(self, root: Path) -> None:
        super().__init__(root)
        self.last_run_id: str | None = None
        self.last_payload: dict | None = None

    def write(self, run_id: str, payload: dict) -> Path:
        path = super().write(run_id, payload)
        self.last_run_id = run_id
        import json
        self.last_payload = json.loads(path.read_text(encoding="utf-8"))
        return path


class SequencedMockAdapterBundle(MockAdapterBundle):
    def __init__(
        self,
        verify_results: list[bool],
        baseline_ok: bool = True,
    ) -> None:
        super().__init__(success=True)
        self.verify_results = list(verify_results)
        self.baseline_ok = baseline_ok
        self.calls: list[str] = []

    def establish_baseline(self) -> StepResult:
        self.calls.append("baseline")
        return StepResult(self.baseline_ok, "baseline ready" if self.baseline_ok else "baseline missing")

    def review(self) -> StepResult:
        self.calls.append("review")
        return StepResult(True, "review ok")

    def build(self) -> StepResult:
        self.calls.append("build")
        return StepResult(True, "build ok")

    def flash(self) -> StepResult:
        self.calls.append("flash")
        return StepResult(True, "flash ok")

    def verify(self) -> StepResult:
        self.calls.append("verify")
        ok = self.verify_results.pop(0)
        return StepResult(ok, "verify ok" if ok else "verify failed")


class CapturingDiagnosisService:
    def __init__(
        self,
        ok: bool = True,
        summary: str = "root cause isolated",
        technical_category: str = "verification",
        auto_repair_allowed: bool = True,
        acceptance_contract: dict[str, object] | None = None,
    ) -> None:
        self.ok = ok
        self.summary = summary
        self.technical_category = technical_category
        self.auto_repair_allowed = auto_repair_allowed
        self.acceptance_contract = acceptance_contract or {"type": "serial_pattern", "expect": "GAME:READY"}
        self.calls = 0
        self.last_timeline: list[dict[str, str | bool]] | None = None

    def diagnose(self, timeline: list[dict[str, str | bool]], verify_result: StepResult) -> DiagnosisResult:
        self.calls += 1
        self.last_timeline = list(timeline)
        return DiagnosisResult(
            ok=self.ok,
            summary=self.summary,
            category="verification",
            source_detail=verify_result.detail,
            pipeline_stage="verify",
            technical_category=self.technical_category,
            auto_repair_allowed=self.auto_repair_allowed,
            acceptance_contract=dict(self.acceptance_contract),
        )


class ConfigurableRepairService:
    def __init__(self, bundle: SequencedMockAdapterBundle, ok: bool = True, summary: str = "repair applied") -> None:
        self.bundle = bundle
        self.ok = ok
        self.summary = summary
        self.calls = 0
        self.last_diagnosis: DiagnosisResult | None = None

    def repair(self, diagnosis: DiagnosisResult, decision: RepairDecision) -> RepairResult:
        self.calls += 1
        self.last_diagnosis = diagnosis
        self.bundle.calls.append("repair")
        return RepairResult(ok=self.ok, summary=self.summary, applied_scope=list(decision.allowed_scope))


class CapturingGenerationService(GenerationService):
    def __init__(
        self,
        *,
        feature_goal: str,
        batch_goal: str,
        allowed_files: list[str],
        acceptance_target: dict[str, object],
    ) -> None:
        self.feature_goal = feature_goal
        self.batch_goal = batch_goal
        self.allowed_files = allowed_files
        self.acceptance_target = acceptance_target

    def generate(
        self,
        *,
        impact_scope: list[str] | None = None,
        dangerous_actions: list[str] | None = None,
        manual_approval_granted: bool = False,
        feature_goal: str | None = None,
        batch_goal: str | None = None,
        allowed_files: list[str] | None = None,
        acceptance_target: dict[str, object] | None = None,
        change_contract=None,
    ):
        return super().generate(
            impact_scope=impact_scope,
            dangerous_actions=dangerous_actions,
            manual_approval_granted=manual_approval_granted,
            feature_goal=feature_goal or self.feature_goal,
            batch_goal=batch_goal or self.batch_goal,
            allowed_files=allowed_files or self.allowed_files,
            acceptance_target=acceptance_target or self.acceptance_target,
        )


class ExecutionTraceAdapter:
    def __init__(self) -> None:
        self.runner = CommandRunner(executor=self._fake_run)

    def _fake_run(self, command: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    def establish_baseline(self) -> StepResult:
        return StepResult(True, "baseline ready")

    def review(self) -> StepResult:
        return StepResult(True, "review ok")

    def build(self) -> StepResult:
        self.runner.run(["make", "-f", "Makefile"])
        return StepResult(True, "execute: make -f Makefile")

    def flash(self) -> StepResult:
        return StepResult(True, "dry-run: openocd -f board.cfg -c program firmware.elf verify reset exit")

    def verify(self) -> StepResult:
        return StepResult(True, "dry-run: serial-capture --port COM3 --baudrate 115200 | tcp-verify --host 127.0.0.1 --port 9000")

    def execution_trace(self) -> list[dict[str, object]]:
        return [{"stage": "build", **item} for item in self.runner.execution_trace()]


def test_cli_module_exposes_app() -> None:
    assert app is not None


def test_mock_loop_reaches_terminate_on_success() -> None:
    bundle = MockAdapterBundle(success=True)
    executor = LoopExecutor(bundle)

    result = executor.run()

    assert result.final_state == "terminate"
    assert result.next_action == "complete"
    assert result.requires_approval is False


def test_executor_uses_state_machine_for_success_path() -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[True], baseline_ok=True)
    state_machine = RecordingStateMachine()
    executor = LoopExecutor(bundle, state_machine=state_machine)

    result = executor.run()

    assert result.final_state == "terminate"
    assert state_machine.transitions == [
        ("review", "passed"),
        ("build", "passed"),
        ("flash", "passed"),
        ("verify", "passed"),
    ]


def test_mock_loop_reaches_diagnose_on_verify_failure() -> None:
    bundle = MockAdapterBundle(success=False)
    executor = LoopExecutor(bundle)

    result = executor.run()

    assert result.final_state == "diagnose"
    assert result.next_action == "inspect_diagnosis"


def test_cold_start_marks_run_record_and_can_complete_after_baseline(tmp_path: Path) -> None:
    bundle = MockAdapterBundle(success=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(
        bundle,
        policy_engine=StubPolicyEngine(PolicyDecision(True, False, "allowed")),
        run_record_writer=writer,
    )

    result = executor.run(cold_start=True)

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert writer.last_payload["cold_start"] is True
    assert writer.last_payload["baseline"]["attempted"] is True


def test_requires_approval_stops_execution_before_build(tmp_path: Path) -> None:
    bundle = MockAdapterBundle(success=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(
        bundle,
        policy_engine=StubPolicyEngine(PolicyDecision(True, True, "approval required")),
        run_record_writer=writer,
    )

    result = executor.run()

    assert result.final_state == "awaiting_approval"
    assert result.requires_approval is True
    assert writer.last_payload is not None
    assert writer.last_payload["requires_approval"] is True


def test_cold_start_establishes_baseline_then_enters_normal_loop(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[True], baseline_ok=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(bundle, run_record_writer=writer)

    result = executor.run(cold_start=True)

    assert result.final_state == "terminate"
    assert bundle.calls == ["baseline", "review", "build", "flash", "verify"]
    assert writer.last_payload is not None
    assert writer.last_payload["baseline"]["attempted"] is True
    assert writer.last_payload["baseline"]["established"] is True


def test_cold_start_baseline_failure_stops_before_review(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[True], baseline_ok=False)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(bundle, run_record_writer=writer)

    result = executor.run(cold_start=True)

    assert result.final_state == "pending_baseline"
    assert bundle.calls == ["baseline"]
    assert writer.last_payload is not None
    assert writer.last_payload["baseline"]["established"] is False


def test_verify_failure_runs_diagnose_then_repair_then_retries_from_review(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False, True])
    writer = CapturingRunRecordWriter(tmp_path)
    diagnosis_service = CapturingDiagnosisService()
    repair_service = ConfigurableRepairService(bundle)
    state_machine = RecordingStateMachine()
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 1, "allowed_scope": ["build_config"]},
        state_machine=state_machine,
    )

    result = executor.run()

    assert result.final_state == "terminate"
    assert bundle.calls == [
        "review",
        "build",
        "flash",
        "verify",
        "repair",
        "review",
        "build",
        "flash",
        "verify",
    ]
    assert diagnosis_service.calls == 1
    assert repair_service.calls == 1
    assert state_machine.transitions == [
        ("review", "passed"),
        ("build", "passed"),
        ("flash", "passed"),
        ("verify", "failed"),
        ("diagnose", "ready"),
        ("repair", "done"),
        ("review", "passed"),
        ("build", "passed"),
        ("flash", "passed"),
        ("verify", "passed"),
    ]
    assert writer.last_payload is not None
    assert writer.last_payload["diagnosis"]["attempted"] is True
    assert writer.last_payload["repair"]["attempted"] is True


def test_run_record_contains_timeline_and_repair_context(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False, True])
    writer = CapturingRunRecordWriter(tmp_path)
    diagnosis_service = CapturingDiagnosisService()
    repair_service = ConfigurableRepairService(bundle)
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 1, "allowed_scope": ["build_config"]},
    )

    result = executor.run()

    assert result.final_state == "terminate"
    assert result.run_record_path is not None
    assert writer.last_run_id is not None
    assert writer.last_payload is not None
    assert writer.last_payload["run_id"] == writer.last_run_id
    assert writer.last_payload["schema_version"] == "1"
    assert writer.last_payload["final_state"] == "terminate"
    assert writer.last_payload["timeline"] == [
        {"state": "review", "ok": True, "detail": "review ok"},
        {"state": "build", "ok": True, "detail": "build ok"},
        {"state": "flash", "ok": True, "detail": "flash ok"},
        {"state": "verify", "ok": False, "detail": "verify failed"},
        {"state": "repair", "ok": True, "detail": "repair applied"},
        {"state": "review", "ok": True, "detail": "review ok"},
        {"state": "build", "ok": True, "detail": "build ok"},
        {"state": "flash", "ok": True, "detail": "flash ok"},
        {"state": "verify", "ok": True, "detail": "verify ok"},
    ]
    assert writer.last_payload["repair_policy"] == {
        "max_repair_cycles": 1,
        "allowed_scope": ["build_config"],
        "repair_cycle_count": 1,
        "budget_exhausted": False,
    }


def test_repair_attempt_creates_workspace_snapshot_metadata(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False, True])
    writer = CapturingRunRecordWriter(tmp_path / "records")
    diagnosis_service = CapturingDiagnosisService()
    repair_service = ConfigurableRepairService(bundle)
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 1, "allowed_scope": ["build_config"]},
    )

    result = executor.run()

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert writer.last_payload["workspace_snapshot"]["snapshot_id"]
    snapshot_path = tmp_path / "snapshots" / f"{writer.last_payload['workspace_snapshot']['snapshot_id']}.json"
    assert snapshot_path.exists()
    assert writer.last_payload["repair_attempts"][0]["patch_plan"]["allowed_scope"] == ["build_config"]
    assert writer.last_payload["repair_attempts"][0]["patch_plan"]["acceptance_contract"] == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }
    assert writer.last_payload["repair_attempts"][0]["stop_reason"] is None


def test_repair_budget_zero_stops_before_repair(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False])
    writer = CapturingRunRecordWriter(tmp_path)
    diagnosis_service = CapturingDiagnosisService()
    repair_service = ConfigurableRepairService(bundle)
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 0, "allowed_scope": ["build_config"]},
    )

    result = executor.run()

    assert result.final_state == "diagnose"
    assert diagnosis_service.calls == 1
    assert repair_service.calls == 0
    assert bundle.calls == ["review", "build", "flash", "verify"]
    assert writer.last_payload is not None
    assert writer.last_payload["repair"]["attempted"] is False
    assert writer.last_payload["repair_policy"]["budget_exhausted"] is True
    assert writer.last_payload["recovery"]["action"] == "inspect_verification_path"


def test_budget_blocked_serial_port_busy_writes_specific_recovery_action(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[False])
    writer = CapturingRunRecordWriter(tmp_path)
    diagnosis_service = CapturingDiagnosisService(
        technical_category="serial_port_busy",
        auto_repair_allowed=False,
    )
    repair_service = ConfigurableRepairService(bundle)
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        diagnosis_service=diagnosis_service,
        repair_service=repair_service,
        repair_policy={"max_repair_cycles": 0, "allowed_scope": ["build_config"]},
    )

    result = executor.run()

    assert result.final_state == "diagnose"
    assert result.next_action == "fix_serial_port_conflict_and_rerun"
    assert writer.last_payload is not None
    assert writer.last_payload["diagnosis"]["technical_category"] == "serial_port_busy"
    assert writer.last_payload["diagnosis"]["auto_repair_allowed"] is False
    assert writer.last_payload["recovery"]["incident"] == "serial_port_busy"
    assert writer.last_payload["recovery"]["action"] == "fix_serial_port_conflict_and_rerun"
    assert writer.last_payload["recovery"]["user_action_required"] is True


def test_executor_blocks_when_target_lock_is_already_held(tmp_path: Path) -> None:
    lock_store = FileLockStore(tmp_path / "locks")
    assert lock_store.acquire("board-a") is True

    bundle = MockAdapterBundle(success=True)
    writer = CapturingRunRecordWriter(tmp_path / "records")
    executor = LoopExecutor(bundle, run_record_writer=writer, lock_store=lock_store)

    result = executor.run(target_id="board-a")

    assert result.final_state == "blocked"
    assert writer.last_payload is not None
    assert writer.last_payload["lock"]["target_id"] == "board-a"
    assert writer.last_payload["lock"]["acquired"] is False


def test_executor_releases_target_lock_after_successful_run(tmp_path: Path) -> None:
    lock_store = FileLockStore(tmp_path / "locks")
    bundle = MockAdapterBundle(success=True)
    executor = LoopExecutor(bundle, lock_store=lock_store)

    result = executor.run(target_id="board-a")

    assert result.final_state == "terminate"
    assert lock_store.acquire("board-a") is True


def test_executor_releases_target_lock_after_early_exit(tmp_path: Path) -> None:
    lock_store = FileLockStore(tmp_path / "locks")
    bundle = MockAdapterBundle(success=True)
    writer = CapturingRunRecordWriter(tmp_path / "records")
    executor = LoopExecutor(
        bundle,
        policy_engine=StubPolicyEngine(PolicyDecision(True, True, "approval required")),
        run_record_writer=writer,
        lock_store=lock_store,
    )

    result = executor.run(target_id="board-a")

    assert result.final_state == "awaiting_approval"
    assert lock_store.acquire("board-a") is True
    assert writer.last_payload is not None
    assert writer.last_payload["lock"]["target_id"] == "board-a"
    assert writer.last_payload["lock"]["acquired"] is True


def test_run_record_binds_toolchain_oracle_and_ai_execution_versions(tmp_path: Path) -> None:
    bundle = MockAdapterBundle(success=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(
        bundle,
        run_record_writer=writer,
        toolchain_manifest=ToolchainManifest(
            schema_version="1.0",
            toolchain_name="arm-gcc",
            gcc_version="13.2.1",
            openocd_version="0.12.0",
            build_system="make",
        ),
        oracle_definition=OracleDefinition(
            schema_version="1.0",
            oracle_version="oracle-2026-06-18",
            validation_script="verify.py",
            success_criteria=["tcp heartbeat"],
            updated_by="tester",
            update_reason="baseline",
        ),
        ai_execution_manifest=AIExecutionManifest(
            schema_version="1.0",
            model_name="gpt-5",
            provider="openai",
            prompt_version="v1",
            reviewer_enabled=True,
        ),
    )

    result = executor.run()

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert writer.last_payload["toolchain_manifest"]["gcc_version"] == "13.2.1"
    assert writer.last_payload["oracle_definition"]["oracle_version"] == "oracle-2026-06-18"
    assert writer.last_payload["oracle_governance"] == {
        "changed": False,
        "requires_approval": False,
        "requires_baseline_reconfirmation": False,
    }
    assert writer.last_payload["ai_execution_manifest"]["model_name"] == "gpt-5"


def test_executor_writes_execution_trace_from_adapter(tmp_path: Path) -> None:
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(ExecutionTraceAdapter(), run_record_writer=writer)

    result = executor.run()

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert writer.last_payload["execution_trace"] == [
        {"stage": "build", "command": ["make", "-f", "Makefile"], "returncode": 0, "stdout": "", "stderr": ""},
    ]


def test_run_record_can_capture_generation_allowed_files_and_acceptance_target(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[True], baseline_ok=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(bundle, run_record_writer=writer)
    executor.generation_service = CapturingGenerationService(
        feature_goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
    )

    result = executor.run()

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert writer.last_payload["generation"]["allowed_files"] == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert writer.last_payload["generation"]["acceptance_target"] == {
        "type": "serial_pattern",
        "expect": "STATUS:OK",
    }
