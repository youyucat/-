# Embedded AI Toolchain Phase 2 Gap Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the remaining V1 gaps between the current Claude/Codex-callable kernel and the canonical embedded toolchain design by making baseline establishment, manifest drift detection, run-record evidence, safety recovery, and diagnosis semantics production-credible.

**Architecture:** Extend the existing single-kernel architecture instead of introducing a distributed scheduler. Phase 2 adds deeper evidence and safety layers under the existing `tool_entrypoints` surface: first make cold-start baseline and manifest persistence real, then upgrade run records into traceable evidence artifacts, then add governed dangerous-action and recovery controls, and finally deepen diagnosis and support-matrix policy behavior without breaking the current loop semantics.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, local JSON artifacts, Typer, existing `tool_entrypoints`, existing loop executor, local filesystem snapshots.

---

## File Structure

### Create

- `src/embedded_ai_toolchain/contracts/baseline.py`
- `src/embedded_ai_toolchain/contracts/evidence.py`
- `src/embedded_ai_toolchain/contracts/safety.py`
- `src/embedded_ai_toolchain/runtime/baseline_store.py`
- `src/embedded_ai_toolchain/runtime/manifest_service.py`
- `src/embedded_ai_toolchain/runtime/workspace_snapshot.py`
- `src/embedded_ai_toolchain/safety/dangerous_actions.py`
- `src/embedded_ai_toolchain/safety/recovery_service.py`
- `src/embedded_ai_toolchain/diagnosis/classifier.py`
- `tests/test_baseline_flow.py`
- `tests/test_manifest_drift.py`
- `tests/test_run_record_evidence.py`
- `tests/test_dangerous_actions.py`
- `tests/test_recovery_service.py`
- `tests/test_diagnosis_classifier.py`
- `tests/test_support_matrix_policy.py`

### Modify

- `src/embedded_ai_toolchain/domain/models.py`
- `src/embedded_ai_toolchain/contracts/intake.py`
- `src/embedded_ai_toolchain/contracts/loop.py`
- `src/embedded_ai_toolchain/contracts/oracle.py`
- `src/embedded_ai_toolchain/contracts/diagnosis.py`
- `src/embedded_ai_toolchain/contracts/repair.py`
- `src/embedded_ai_toolchain/agent_api/intake_api.py`
- `src/embedded_ai_toolchain/agent_api/loop_api.py`
- `src/embedded_ai_toolchain/agent_api/oracle_api.py`
- `src/embedded_ai_toolchain/agent_api/diagnosis_api.py`
- `src/embedded_ai_toolchain/agent_api/repair_api.py`
- `src/embedded_ai_toolchain/intake/session_service.py`
- `src/embedded_ai_toolchain/oracle/service.py`
- `src/embedded_ai_toolchain/diagnosis/service.py`
- `src/embedded_ai_toolchain/repair/service.py`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/policy/engine.py`
- `src/embedded_ai_toolchain/profile/effective_profile.py`
- `src/embedded_ai_toolchain/profile/rule_resolver.py`
- `src/embedded_ai_toolchain/runtime/run_record.py`
- `src/embedded_ai_toolchain/tool_entrypoints.py`
- `README.md`

### Existing references to read during execution

- `C:\Users\Administrator\Documents\Codex\2026-06-18\ai-arm-gcc-openocd-tcp-agent\outputs\2026-06-18-embedded-ai-toolchain-v1-design.md`
- `F:\AI-tool\docs\superpowers\plans\2026-06-18-embedded-ai-toolchain-full-design-implementation.md`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/domain/models.py`
- `src/embedded_ai_toolchain/runtime/run_record.py`
- `tests/test_agent_api.py`
- `tests/test_executor_mocked_loop.py`

## Task 1: Make cold-start baseline establishment and manifest persistence real

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/baseline.py`
- Create: `src/embedded_ai_toolchain/runtime/baseline_store.py`
- Create: `src/embedded_ai_toolchain/runtime/manifest_service.py`
- Create: `tests/test_baseline_flow.py`
- Create: `tests/test_manifest_drift.py`
- Modify: `src/embedded_ai_toolchain/domain/models.py`
- Modify: `src/embedded_ai_toolchain/contracts/intake.py`
- Modify: `src/embedded_ai_toolchain/agent_api/intake_api.py`
- Modify: `src/embedded_ai_toolchain/agent_api/loop_api.py`
- Modify: `src/embedded_ai_toolchain/intake/session_service.py`
- Modify: `src/embedded_ai_toolchain/oracle/service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`

- [ ] **Step 1: Write the failing cold-start baseline intake test**

```python
from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import run_intake_tool


def test_run_intake_tool_marks_project_as_pending_first_baseline_when_no_baseline_exists(
    tmp_path: Path,
) -> None:
    payload = run_intake_tool(
        {
            "project_name": "demo",
            "project_root": str(tmp_path),
            "chip_name": "STM32F103C8T6",
            "package": "LQFP48",
            "flash_kb": 64,
            "ram_kb": 20,
            "debug_interface": "swd",
            "clock_source": "hse",
            "pin_map": {"uart1_tx": "PA9", "uart1_rx": "PA10"},
            "toolchain_name": "arm-gcc",
            "verification_mode": "serial+tcp",
            "governance_mode": "checkpoint",
            "auto_repair_scope": ["build_config"],
            "unknowns": [],
            "baseline_path": None,
        }
    )

    assert payload["cold_start"] is True
    assert payload["phase0"]["baseline_confirmation"]["requires_establishment"] is True
    assert payload["baseline_candidate"]["status"] == "missing"
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_baseline_flow.py::test_run_intake_tool_marks_project_as_pending_first_baseline_when_no_baseline_exists -v
```

Expected:

```text
FAIL because baseline_candidate or requires_establishment is missing
```

- [ ] **Step 3: Add baseline contracts and store**

```python
# src/embedded_ai_toolchain/contracts/baseline.py
from pathlib import Path

from pydantic import BaseModel


class BaselineCandidate(BaseModel):
    status: str
    baseline_id: str | None = None
    baseline_path: Path | None = None
    requires_establishment: bool


class BaselineRecord(BaseModel):
    schema_version: str
    baseline_id: str
    project_name: str
    oracle_version: str
    toolchain_fingerprint: str
    ai_fingerprint: str
    established_from_cold_start: bool
```

```python
# src/embedded_ai_toolchain/runtime/baseline_store.py
import json
from pathlib import Path

from embedded_ai_toolchain.contracts.baseline import BaselineRecord


class BaselineStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, record: BaselineRecord) -> Path:
        path = self.root / f"{record.baseline_id}.json"
        path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
        return path

    def read(self, baseline_id: str) -> BaselineRecord:
        path = self.root / f"{baseline_id}.json"
        return BaselineRecord.model_validate_json(path.read_text(encoding="utf-8"))
```

- [ ] **Step 4: Add manifest fingerprint service**

```python
# src/embedded_ai_toolchain/runtime/manifest_service.py
import hashlib
import json


class ManifestService:
    def fingerprint(self, payload: dict) -> str:
        normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
```

- [ ] **Step 5: Wire intake response to return a baseline candidate**

```python
# src/embedded_ai_toolchain/contracts/intake.py
from embedded_ai_toolchain.contracts.baseline import BaselineCandidate


class IntakeResponse(BaseModel):
    can_proceed: bool
    cold_start: bool
    unknowns: list[UnknownItem]
    normalized_project_profile: ProjectProfile
    normalized_target_manifest: TargetManifest
    phase0: Phase0Record
    baseline_candidate: BaselineCandidate
```

```python
# src/embedded_ai_toolchain/intake/session_service.py
from embedded_ai_toolchain.contracts.baseline import BaselineCandidate

    def build_baseline_candidate(self, baseline_path: Path | None) -> BaselineCandidate:
        if baseline_path is None:
            return BaselineCandidate(status="missing", requires_establishment=True)
        return BaselineCandidate(
            status="present",
            baseline_path=baseline_path,
            requires_establishment=False,
        )
```

- [ ] **Step 6: Add failing drift test**

```python
from embedded_ai_toolchain.runtime.manifest_service import ManifestService


def test_manifest_service_detects_toolchain_drift() -> None:
    service = ManifestService()

    original = service.fingerprint({"gcc_version": "13.2.1", "openocd_version": "0.12.0"})
    drifted = service.fingerprint({"gcc_version": "14.0.0", "openocd_version": "0.12.0"})

    assert original != drifted
```

- [ ] **Step 7: Run the manifest drift test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_manifest_drift.py::test_manifest_service_detects_toolchain_drift -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.runtime.manifest_service'
```

- [ ] **Step 8: Extend executor baseline path with persisted manifest fingerprints**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# when cold_start=True and baseline succeeds:
# - compute toolchain fingerprint
# - compute ai fingerprint
# - persist a BaselineRecord
# - write baseline_id and fingerprints into the run record
```

- [ ] **Step 9: Re-run the baseline and manifest tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_baseline_flow.py F:\AI-tool\tests\test_manifest_drift.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 10: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\baseline.py F:\AI-tool\src\embedded_ai_toolchain\runtime\baseline_store.py F:\AI-tool\src\embedded_ai_toolchain\runtime\manifest_service.py F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\tests\test_baseline_flow.py F:\AI-tool\tests\test_manifest_drift.py
git commit -m "feat: persist baseline records and manifest fingerprints"
```

## Task 2: Upgrade run records into traceable evidence artifacts

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/evidence.py`
- Create: `tests/test_run_record_evidence.py`
- Modify: `src/embedded_ai_toolchain/domain/models.py`
- Modify: `src/embedded_ai_toolchain/contracts/loop.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/agent_api/loop_api.py`

- [ ] **Step 1: Write the failing run-record evidence test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_records_timestamps_and_evidence_paths(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["timeline_meta"]["started_at"]
    assert payload["timeline_meta"]["finished_at"]
    assert payload["evidence"]["raw_paths"] == []
    assert payload["repair_attempts"] == []
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_run_record_evidence.py::test_run_loop_records_timestamps_and_evidence_paths -v
```

Expected:

```text
FAIL because timeline_meta or evidence is missing
```

- [ ] **Step 3: Add evidence contracts**

```python
# src/embedded_ai_toolchain/contracts/evidence.py
from pydantic import BaseModel, Field


class TimelineMeta(BaseModel):
    started_at: str
    finished_at: str


class EvidenceRecord(BaseModel):
    raw_paths: list[str] = Field(default_factory=list)
    summaries: list[str] = Field(default_factory=list)


class RepairAttemptRecord(BaseModel):
    cycle: int
    summary: str
    rolled_back: bool
```

- [ ] **Step 4: Extend run record writer defaults**

```python
# src/embedded_ai_toolchain/runtime/run_record.py
# default payload keys:
# - timeline_meta
# - evidence
# - repair_attempts
```

- [ ] **Step 5: Add UTC timestamps and repair-attempt collection in executor**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
from datetime import UTC, datetime

started_at = datetime.now(UTC).isoformat()
finished_at = datetime.now(UTC).isoformat()

# record each repair cycle into repair_attempts with summary and rolled_back=False
```

- [ ] **Step 6: Re-run the run-record evidence test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_run_record_evidence.py::test_run_loop_records_timestamps_and_evidence_paths -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\evidence.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\tests\test_run_record_evidence.py
git commit -m "feat: add run record evidence and timeline metadata"
```

## Task 3: Add dangerous-action governance, workspace snapshots, and recovery actions

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/safety.py`
- Create: `src/embedded_ai_toolchain/runtime/workspace_snapshot.py`
- Create: `src/embedded_ai_toolchain/safety/dangerous_actions.py`
- Create: `src/embedded_ai_toolchain/safety/recovery_service.py`
- Create: `tests/test_dangerous_actions.py`
- Create: `tests/test_recovery_service.py`
- Modify: `src/embedded_ai_toolchain/contracts/loop.py`
- Modify: `src/embedded_ai_toolchain/policy/engine.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/agent_api/loop_api.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing dangerous-action policy test**

```python
from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_dangerous_flash_layout_change_requires_manual_approval() -> None:
    decision = PolicyEngine().allow_action(
        action="modify_flash_layout",
        scenario_rules={"modify_flash_layout": True},
        capability_rules={"modify_flash_layout": True},
        governance_rules={"mode": "full_auto"},
    )

    assert decision.allowed is True
    assert decision.requires_approval is True
    assert decision.reason == "approval required for dangerous action"
```

- [ ] **Step 2: Run the policy test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_dangerous_actions.py::test_dangerous_flash_layout_change_requires_manual_approval -v
```

Expected:

```text
FAIL because modify_flash_layout is not in the dangerous action catalog
```

- [ ] **Step 3: Add dangerous-action catalog**

```python
# src/embedded_ai_toolchain/safety/dangerous_actions.py
DANGEROUS_ACTION_CATALOG = {
    "modify_flash_layout": "flash memory layout is high risk",
    "modify_boot_config": "boot path changes require manual confirmation",
    "update_oracle_definition": "verification standard changes require approval",
}
```

- [ ] **Step 4: Add workspace snapshot utility**

```python
# src/embedded_ai_toolchain/runtime/workspace_snapshot.py
import json
from pathlib import Path


class WorkspaceSnapshotStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, snapshot_id: str, payload: dict) -> Path:
        path = self.root / f"{snapshot_id}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
```

- [ ] **Step 5: Write the failing recovery action test**

```python
from embedded_ai_toolchain.safety.recovery_service import RecoveryService


def test_recovery_service_requests_manual_power_cycle_for_hung_target() -> None:
    recovery = RecoveryService().plan("openocd_hung_target")

    assert recovery["action"] == "request_manual_power_cycle"
    assert recovery["requires_approval"] is False
```

- [ ] **Step 6: Run the recovery test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_recovery_service.py::test_recovery_service_requests_manual_power_cycle_for_hung_target -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.safety.recovery_service'
```

- [ ] **Step 7: Implement minimal recovery planner**

```python
# src/embedded_ai_toolchain/safety/recovery_service.py
class RecoveryService:
    def plan(self, incident: str) -> dict[str, object]:
        if incident == "openocd_hung_target":
            return {
                "action": "request_manual_power_cycle",
                "requires_approval": False,
                "detail": "target appears hung; manual power cycle required",
            }
        return {
            "action": "retry_connection",
            "requires_approval": False,
            "detail": "safe automatic retry",
        }
```

- [ ] **Step 8: Wire policy and executor to record dangerous-action and snapshot metadata**

```python
# src/embedded_ai_toolchain/policy/engine.py
from embedded_ai_toolchain.safety.dangerous_actions import DANGEROUS_ACTION_CATALOG

# treat any action in DANGEROUS_ACTION_CATALOG as approval-required
```

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# before first repair cycle, persist a workspace snapshot metadata record
# write dangerous_action and recovery fields into the run record when present
```

- [ ] **Step 9: Re-run dangerous-action and recovery tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_dangerous_actions.py F:\AI-tool\tests\test_recovery_service.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 10: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\safety.py F:\AI-tool\src\embedded_ai_toolchain\runtime\workspace_snapshot.py F:\AI-tool\src\embedded_ai_toolchain\safety\dangerous_actions.py F:\AI-tool\src\embedded_ai_toolchain\safety\recovery_service.py F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\tests\test_dangerous_actions.py F:\AI-tool\tests\test_recovery_service.py
git commit -m "feat: add dangerous actions and recovery planning"
```

## Task 4: Deepen diagnosis into layered classification and verification-script separation

**Files:**
- Create: `src/embedded_ai_toolchain/diagnosis/classifier.py`
- Create: `tests/test_diagnosis_classifier.py`
- Modify: `src/embedded_ai_toolchain/contracts/diagnosis.py`
- Modify: `src/embedded_ai_toolchain/diagnosis/service.py`
- Modify: `src/embedded_ai_toolchain/agent_api/diagnosis_api.py`
- Modify: `src/embedded_ai_toolchain/contracts/repair.py`
- Modify: `src/embedded_ai_toolchain/repair/service.py`

- [ ] **Step 1: Write the failing layered diagnosis test**

```python
from embedded_ai_toolchain.diagnosis.classifier import DiagnosisClassifier


def test_diagnosis_classifier_separates_verification_script_fault_from_firmware_fault() -> None:
    result = DiagnosisClassifier().classify(
        timeline=[{"state": "verify", "ok": False, "detail": "python verify.py crashed"}],
        verify_detail="python verify.py crashed",
    )

    assert result["pipeline_stage"] == "verify"
    assert result["technical_category"] == "verification_script"
    assert result["auto_repair_allowed"] is False
```

- [ ] **Step 2: Run the diagnosis test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_classifier.py::test_diagnosis_classifier_separates_verification_script_fault_from_firmware_fault -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.diagnosis.classifier'
```

- [ ] **Step 3: Implement minimal diagnosis classifier**

```python
# src/embedded_ai_toolchain/diagnosis/classifier.py
class DiagnosisClassifier:
    def classify(self, timeline: list[dict[str, str | bool]], verify_detail: str) -> dict[str, object]:
        detail = verify_detail.lower()
        if "verify.py" in detail or "script" in detail:
            technical_category = "verification_script"
            auto_repair_allowed = False
        elif "tcp" in detail:
            technical_category = "tcp_verification"
            auto_repair_allowed = True
        else:
            technical_category = "verification"
            auto_repair_allowed = True
        return {
            "pipeline_stage": "verify",
            "technical_category": technical_category,
            "auto_repair_allowed": auto_repair_allowed,
            "evidence_summary": verify_detail,
        }
```

- [ ] **Step 4: Extend diagnosis and repair contracts**

```python
# src/embedded_ai_toolchain/contracts/diagnosis.py
class DiagnosisResponse(BaseModel):
    ok: bool
    summary: str
    category: str
    source_detail: str
    next_action: str
    pipeline_stage: str
    technical_category: str
    auto_repair_allowed: bool
```

```python
# src/embedded_ai_toolchain/contracts/repair.py
class RepairRequest(BaseModel):
    diagnosis_category: str
    diagnosis_summary: str
    diagnosis_source_detail: str
    repair_cycle_count: int
    max_repair_cycles: int
    allowed_scope: list[str]
    auto_repair_allowed: bool
```

- [ ] **Step 5: Update diagnosis and repair services to respect the classifier**

```python
# src/embedded_ai_toolchain/diagnosis/service.py
from embedded_ai_toolchain.diagnosis.classifier import DiagnosisClassifier

# map classifier output into DiagnosisResult with ok=False only when evidence is insufficient
```

```python
# src/embedded_ai_toolchain/repair/service.py
# if auto_repair_allowed is False:
#   return RepairResult(ok=False, summary="auto repair blocked by diagnosis policy", applied_scope=[])
```

- [ ] **Step 6: Re-run the diagnosis classifier test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_classifier.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\diagnosis\classifier.py F:\AI-tool\src\embedded_ai_toolchain\contracts\diagnosis.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py F:\AI-tool\src\embedded_ai_toolchain\contracts\repair.py F:\AI-tool\src\embedded_ai_toolchain\repair\service.py F:\AI-tool\tests\test_diagnosis_classifier.py
git commit -m "feat: add layered diagnosis classification"
```

## Task 5: Formalize support-matrix and capability-policy behavior

**Files:**
- Create: `tests/test_support_matrix_policy.py`
- Modify: `src/embedded_ai_toolchain/domain/enums.py`
- Modify: `src/embedded_ai_toolchain/domain/models.py`
- Modify: `src/embedded_ai_toolchain/profile/effective_profile.py`
- Modify: `src/embedded_ai_toolchain/profile/rule_resolver.py`
- Modify: `src/embedded_ai_toolchain/policy/engine.py`
- Modify: `src/embedded_ai_toolchain/contracts/intake.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing support-matrix policy test**

```python
from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_blocks_generic_rtos_when_only_freertos_is_formally_supported() -> None:
    decision = PolicyEngine().allow_action(
        action="execute_loop",
        scenario_rules={"scenario_supported": False},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "full_auto"},
    )

    assert decision.allowed is False
    assert decision.reason == "blocked by scenario rule"
```

- [ ] **Step 2: Run the support-matrix test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_matrix_policy.py::test_policy_blocks_generic_rtos_when_only_freertos_is_formally_supported -v
```

Expected:

```text
FAIL because scenario support state is not interpreted consistently
```

- [ ] **Step 3: Add explicit support-state enums**

```python
# src/embedded_ai_toolchain/domain/enums.py
class SupportLevel(StrEnum):
    FORMAL = "formal"
    EXPERIMENTAL = "experimental"
    UNSUPPORTED = "unsupported"
```

- [ ] **Step 4: Extend effective profile with support metadata**

```python
# src/embedded_ai_toolchain/profile/effective_profile.py
# include:
# - scenario_support_level
# - chip_support_level
# - capability_level
# and preserve current effective_rule_order
```

- [ ] **Step 5: Apply support-level blocks in policy resolution**

```python
# src/embedded_ai_toolchain/policy/engine.py
if scenario_rules.get("scenario_supported") is False:
    return PolicyDecision(False, False, "blocked by scenario rule")
```

- [ ] **Step 6: Re-run the support-matrix policy test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_matrix_policy.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\domain\enums.py F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py F:\AI-tool\tests\test_support_matrix_policy.py
git commit -m "feat: formalize support matrix policy behavior"
```

## Spec Coverage Review

- Covered: cold-start baseline establishment and baseline identity from sections 6.2, 9.5, 12.3, and 17.2.
- Covered: toolchain and AI manifest fingerprints plus drift detection from sections 13.1 and 13.2.
- Covered: richer run-record evidence and timestamps from section 14.
- Covered: dangerous-action catalog, recovery actions, and snapshot metadata from sections 12.4, 12.5, and 13.3.
- Covered: layered diagnosis and verification-script separation from sections 10 and 19.
- Covered: formal support-matrix behavior from sections 9, 16, 17, and 18.

Known remaining gap after this plan:
- This phase still does not introduce a true distributed multi-agent scheduler with distinct runtime identities for author/build/flash/verify/review agents. It continues the current single-kernel architecture, but with stronger evidence, policy, and safety semantics.
