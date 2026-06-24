# Embedded AI Toolchain V1 Final Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a release-ready V1 embedded AI toolchain that is Claude/Codex-callable, rigorously governed, real-hardware validated on the formal STM32 matrix, and upgrade-safe for future enterprise/distributed evolution.

**Architecture:** Keep the existing single-kernel callable architecture, but finish it as a platform kernel rather than a local script system. The remaining work completes hard-gated intake, layered rule resolution, real review/governor behavior, bounded diagnosis/repair, multi-backend real execution, complete typed artifacts, and formal real-hardware acceptance.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, local JSON artifact stores, ARM GCC, OpenOCD, ST-Link, J-Link, serial capture, TCP verification, existing `tool_entrypoints`, existing `LoopExecutor`, existing manifest and artifact services.

---

## File Structure

### Create

- `F:\AI-tool\docs\superpowers\plans\2026-06-19-embedded-ai-toolchain-v1-final-implementation-plan.md`
- `F:\AI-tool\tests\test_phase0_session_persistence.py`
- `F:\AI-tool\tests\test_policy_layered_decision_matrix.py`
- `F:\AI-tool\tests\test_dangerous_action_governance.py`
- `F:\AI-tool\tests\test_real_backend_preflight.py`
- `F:\AI-tool\tests\test_stlink_backend.py`
- `F:\AI-tool\tests\test_jlink_backend.py`
- `F:\AI-tool\tests\test_run_record_schema_completion.py`
- `F:\AI-tool\tests\test_formal_support_matrix_release_gate.py`
- `F:\AI-tool\tests\test_real_hardware_acceptance_contract.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\phase0_session.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\policy_decision.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\dangerous_action.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\hardware_acceptance.py`
- `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\stlink.py`
- `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\jlink.py`
- `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\preflight.py`
- `F:\AI-tool\src\embedded_ai_toolchain\runtime\phase0_session_store.py`
- `F:\AI-tool\src\embedded_ai_toolchain\release\formal_support_gate.py`
- `F:\AI-tool\src\embedded_ai_toolchain\release\hardware_acceptance.py`

### Modify

- `F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\run_record.py`
- `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\loop_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\diagnosis_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\repair_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\intake\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py`
- `F:\AI-tool\src\embedded_ai_toolchain\policy\effective_rules.py`
- `F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py`
- `F:\AI-tool\src\embedded_ai_toolchain\profile\rule_resolver.py`
- `F:\AI-tool\src\embedded_ai_toolchain\generation\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\review\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\governor\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\classifier.py`
- `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\evidence_service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\repair\patch_planner.py`
- `F:\AI-tool\src\embedded_ai_toolchain\repair\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py`
- `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`
- `F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py`
- `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md`
- `F:\AI-tool\README.md`

## Task 1: Finish Phase 0 as a persistent hard gate

**Files:**
- Create: `F:\AI-tool\tests\test_phase0_session_persistence.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\phase0_session.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\runtime\phase0_session_store.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\intake\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py`
- Modify: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md`

- [ ] **Step 1: Write the failing Phase 0 session persistence test**

```python
from pathlib import Path

from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def test_run_intake_persists_phase0_session_and_allows_incremental_completion(tmp_path: Path) -> None:
    request = IntakeRequest(
        project_name="demo",
        project_root=tmp_path,
        chip_name="STM32F103C8T6",
        package="LQFP48",
        flash_kb=64,
        ram_kb=20,
        debug_interface="swd",
        clock_source="hse",
        pin_map={"uart1_tx": "PA9"},
        toolchain_name="arm-gcc",
        verification_mode="serial+tcp",
        governance_mode="checkpoint",
        auto_repair_scope=["build_config"],
        unknowns=[
            {
                "schema_version": "1.0",
                "key": "pin_map_complete",
                "severity": "blocking",
                "question": "Confirm all peripheral pin mappings.",
            }
        ],
        baseline_path=None,
    )

    first = run_intake(request)
    second = run_intake(
        request.model_copy(
            update={
                "pin_map": {"uart1_tx": "PA9", "uart1_rx": "PA10"},
                "unknowns": [],
            }
        )
    )

    assert first.can_proceed is False
    assert first.next_action == "resolve_unknowns"
    assert first.phase0_session_id is not None
    assert second.can_proceed is True
    assert second.phase0_session_id == first.phase0_session_id
```

- [ ] **Step 2: Run the new test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_phase0_session_persistence.py::test_run_intake_persists_phase0_session_and_allows_incremental_completion -v
```

Expected:

```text
FAIL because the intake response does not persist or reuse a Phase 0 session id
```

- [ ] **Step 3: Implement the typed Phase 0 session contract and store**

```python
from pydantic import BaseModel


class Phase0SessionRecord(BaseModel):
    session_id: str
    project_name: str
    project_root: str
    blocking_unknown_keys: list[str]
    phase0_complete: bool
```

```python
import json
from pathlib import Path

from embedded_ai_toolchain.contracts.phase0_session import Phase0SessionRecord


class Phase0SessionStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, record: Phase0SessionRecord) -> Path:
        path = self.root / f"{record.session_id}.json"
        path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
        return path
```

- [ ] **Step 4: Add `phase0_session_id` to the intake response and wire persistence**

```python
class IntakeResponse(BaseModel):
    can_proceed: bool
    cold_start: bool
    phase0_session_id: str | None = None
    blocking_unknown_keys: list[str] = Field(default_factory=list)
    next_action: str
```

- [ ] **Step 5: Re-run the Phase 0 session test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_phase0_session_persistence.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\tests\test_phase0_session_persistence.py F:\AI-tool\src\embedded_ai_toolchain\contracts\phase0_session.py F:\AI-tool\src\embedded_ai_toolchain\runtime\phase0_session_store.py F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py F:\AI-tool\src\embedded_ai_toolchain\intake\service.py F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md
git commit -m "feat: persist phase0 hard-gate intake sessions"
```

## Task 2: Finish layered rule resolution and effective profile governance

**Files:**
- Create: `F:\AI-tool\tests\test_policy_layered_decision_matrix.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\policy_decision.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\policy\effective_rules.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\profile\rule_resolver.py`

- [ ] **Step 1: Write the failing layered policy matrix test**

```python
from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_engine_blocks_when_safety_conflicts_with_governance_allow() -> None:
    decision = PolicyEngine().allow_action(
        action="flash_target",
        scenario_rules={"flash_target": True},
        capability_rules={"flash_target": True},
        governance_rules={"mode": "full_auto", "flash_target": True},
        safety_rules={"flash_target": False},
    )

    assert decision.allowed is False
    assert decision.winning_layer == "safety"
```

- [ ] **Step 2: Run the policy matrix test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_policy_layered_decision_matrix.py::test_policy_engine_blocks_when_safety_conflicts_with_governance_allow -v
```

Expected:

```text
FAIL because the engine does not yet emit a complete explicit layered decision contract
```

- [ ] **Step 3: Add a typed layered decision contract**

```python
from pydantic import BaseModel, Field


class LayeredPolicyDecision(BaseModel):
    action: str
    allowed: bool
    requires_approval: bool
    winning_layer: str
    reason: str
    evaluated_layers: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Wire the policy engine to always return an explicit layered decision**

```python
return LayeredPolicyDecision(
    action=action,
    allowed=False,
    requires_approval=False,
    winning_layer="safety",
    reason="blocked by safety rule",
    evaluated_layers=["safety", "scenario", "capability", "governance"],
)
```

- [ ] **Step 5: Re-run the policy matrix test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_policy_layered_decision_matrix.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\tests\test_policy_layered_decision_matrix.py F:\AI-tool\src\embedded_ai_toolchain\contracts\policy_decision.py F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py F:\AI-tool\src\embedded_ai_toolchain\policy\effective_rules.py F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py F:\AI-tool\src\embedded_ai_toolchain\profile\rule_resolver.py
git commit -m "feat: complete layered policy and effective profile decisions"
```

## Task 3: Turn review and governor into real dangerous-action governance

**Files:**
- Create: `F:\AI-tool\tests\test_dangerous_action_governance.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\dangerous_action.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\review\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\governor\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\generation\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`

- [ ] **Step 1: Write the failing dangerous-action review test**

```python
from embedded_ai_toolchain.review.service import ReviewService


def test_review_service_blocks_oracle_change_without_manual_approval() -> None:
    result = ReviewService().review(
        generated_change={
            "impact_scope": ["oracle_definition"],
            "dangerous_actions": ["modify_oracle_definition"],
            "manual_approval_granted": False,
        }
    )

    assert result.passed is False
    assert result.must_fix == ["manual approval required for Oracle changes"]
```

- [ ] **Step 2: Run the dangerous-action review test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_dangerous_action_governance.py::test_review_service_blocks_oracle_change_without_manual_approval -v
```

Expected:

```text
FAIL because review does not yet evaluate dangerous action semantics
```

- [ ] **Step 3: Add a typed dangerous action contract**

```python
from pydantic import BaseModel


class DangerousActionRecord(BaseModel):
    action: str
    risk_level: str
    requires_manual_approval: bool
```

- [ ] **Step 4: Implement minimal real review/governor dangerous action handling**

```python
if "modify_oracle_definition" in dangerous_actions and not manual_approval_granted:
    return ReviewRecord(
        attempted=True,
        passed=False,
        risk_level="high",
        must_fix=["manual approval required for Oracle changes"],
        rule_hits=["safety.oracle.manual_approval_required"],
    )
```

- [ ] **Step 5: Re-run the dangerous-action governance tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_dangerous_action_governance.py F:\AI-tool\tests\test_review_governor_enforcement.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\tests\test_dangerous_action_governance.py F:\AI-tool\src\embedded_ai_toolchain\contracts\dangerous_action.py F:\AI-tool\src\embedded_ai_toolchain\review\service.py F:\AI-tool\src\embedded_ai_toolchain\governor\service.py F:\AI-tool\src\embedded_ai_toolchain\generation\service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py
git commit -m "feat: enforce dangerous action governance in review and governor"
```

## Task 4: Strengthen diagnosis and repair into bounded behavior

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\classifier.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\evidence_service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\repair\patch_planner.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\repair\service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\diagnosis_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\repair_api.py`

- [ ] **Step 1: Write the failing verification-script-vs-firmware diagnosis test**

```python
from embedded_ai_toolchain.adapters.base import StepResult
from embedded_ai_toolchain.diagnosis.service import DiagnosisService


def test_diagnosis_service_distinguishes_verification_script_fault_from_firmware_fault() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "verify.py crashed with traceback"},
        ],
        verify_result=StepResult(False, "verify.py crashed with traceback"),
    )

    assert result.technical_category == "verification_script"
    assert result.auto_repair_allowed is False
```

- [ ] **Step 2: Run the diagnosis test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_evidence_aggregation.py::test_diagnosis_service_includes_multiple_evidence_inputs_in_summary F:\AI-tool\tests\test_diagnosis_classifier.py::test_diagnosis_classifier_separates_verification_script_fault_from_firmware_fault -v
```

Expected:

```text
FAIL because diagnosis or repair boundaries are not yet strong enough for all formal categories
```

- [ ] **Step 3: Strengthen diagnosis evidence and repair stop semantics**

```python
if "verify.py" in detail or "traceback" in detail:
    technical_category = "verification_script"
    auto_repair_allowed = False
```

```python
return RepairResultRecord(
    ok=False,
    summary="auto repair blocked by diagnosis policy",
    applied_scope=[],
    patch_plan=patch_plan,
    stop_reason="diagnosis_blocked_auto_repair",
)
```

- [ ] **Step 4: Re-run diagnosis and repair tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_evidence_aggregation.py F:\AI-tool\tests\test_diagnosis_classifier.py F:\AI-tool\tests\test_repair_patch_plan.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\diagnosis\classifier.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\evidence_service.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py F:\AI-tool\src\embedded_ai_toolchain\repair\patch_planner.py F:\AI-tool\src\embedded_ai_toolchain\repair\service.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\diagnosis_api.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\repair_api.py
git commit -m "feat: strengthen diagnosis categories and bounded repair behavior"
```

## Task 5: Complete preflight and multi-backend real execution

**Files:**
- Create: `F:\AI-tool\tests\test_real_backend_preflight.py`
- Create: `F:\AI-tool\tests\test_stlink_backend.py`
- Create: `F:\AI-tool\tests\test_jlink_backend.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\preflight.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\stlink.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\jlink.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\loop_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`

- [ ] **Step 1: Write the failing preflight block test**

```python
from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_blocks_real_flash_when_preflight_chip_identity_is_missing(tmp_path):
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            adapter_mode="real",
            execution_mode="execute",
            approval_granted=True,
            makefile="Makefile",
            board_cfg="board.cfg",
            firmware_elf="firmware.elf",
            serial_port="COM3",
            serial_baudrate=115200,
            tcp_host="127.0.0.1",
            tcp_port=9000,
        )
    )

    assert result.final_state == "blocked"
```

- [ ] **Step 2: Run the preflight test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_backend_preflight.py::test_run_loop_blocks_real_flash_when_preflight_chip_identity_is_missing -v
```

Expected:

```text
FAIL because real execution does not yet enforce a complete formal preflight contract
```

- [ ] **Step 3: Implement typed preflight checks and ST-Link/J-Link backends**

```python
class FlashPreflight:
    def evaluate(self, *, target_id: str | None, board_cfg: str | None) -> tuple[bool, str]:
        if not target_id:
            return False, "missing target identity"
        if not board_cfg:
            return False, "missing backend configuration"
        return True, "preflight ok"
```

```python
class STLinkAdapter:
    def flash_command(self, firmware_elf: str) -> list[str]:
        return ["st-flash", "--reset", "write", firmware_elf, "0x08000000"]
```

```python
class JLinkAdapter:
    def flash_command(self, firmware_elf: str) -> list[str]:
        return ["JLinkExe", "-CommandFile", firmware_elf]
```

- [ ] **Step 4: Re-run backend preflight and backend tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_backend_preflight.py F:\AI-tool\tests\test_stlink_backend.py F:\AI-tool\tests\test_jlink_backend.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_real_backend_preflight.py F:\AI-tool\tests\test_stlink_backend.py F:\AI-tool\tests\test_jlink_backend.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\preflight.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\stlink.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\jlink.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\loop_api.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py
git commit -m "feat: add real backend preflight and stlink jlink adapters"
```

## Task 6: Complete typed audit artifacts and release gate checks

**Files:**
- Create: `F:\AI-tool\tests\test_run_record_schema_completion.py`
- Create: `F:\AI-tool\tests\test_formal_support_matrix_release_gate.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\hardware_acceptance.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\release\formal_support_gate.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\run_record.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py`
- Modify: `F:\AI-tool\README.md`
- Modify: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md`

- [ ] **Step 1: Write the failing release-gate support test**

```python
from embedded_ai_toolchain.release.formal_support_gate import FormalSupportGate


def test_formal_support_gate_requires_real_hardware_matrix_completion() -> None:
    gate = FormalSupportGate()
    result = gate.evaluate(
        hardware_results={
            "stm32f1_baremetal": True,
            "stm32f4_baremetal": True,
            "stm32f4_freertos": False,
            "stm32h7_freertos": False,
        }
    )

    assert result.release_ready is False
    assert "real hardware matrix incomplete" in result.reasons
```

- [ ] **Step 2: Run the release-gate test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_formal_support_matrix_release_gate.py::test_formal_support_gate_requires_real_hardware_matrix_completion -v
```

Expected:

```text
FAIL because no formal support release gate exists yet
```

- [ ] **Step 3: Add minimal formal support gate and complete typed run record fields**

```python
from pydantic import BaseModel, Field


class ReleaseGateResult(BaseModel):
    release_ready: bool
    reasons: list[str] = Field(default_factory=list)
```

```python
if not all(hardware_results.values()):
    return ReleaseGateResult(
        release_ready=False,
        reasons=["real hardware matrix incomplete"],
    )
```

- [ ] **Step 4: Re-run release-gate and run-record schema tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_formal_support_matrix_release_gate.py F:\AI-tool\tests\test_run_record_schema_completion.py F:\AI-tool\tests\test_run_record_evidence.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_run_record_schema_completion.py F:\AI-tool\tests\test_formal_support_matrix_release_gate.py F:\AI-tool\src\embedded_ai_toolchain\contracts\hardware_acceptance.py F:\AI-tool\src\embedded_ai_toolchain\release\formal_support_gate.py F:\AI-tool\src\embedded_ai_toolchain\contracts\run_record.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\README.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md
git commit -m "feat: add typed release gates and complete run record audit schema"
```

## Task 7: Formal real-hardware acceptance contract

**Files:**
- Create: `F:\AI-tool\tests\test_real_hardware_acceptance_contract.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\release\hardware_acceptance.py`
- Modify: `F:\AI-tool\README.md`

- [ ] **Step 1: Write the failing real hardware acceptance contract test**

```python
from embedded_ai_toolchain.release.hardware_acceptance import HardwareAcceptanceMatrix


def test_hardware_acceptance_matrix_declares_all_formal_v1_targets() -> None:
    matrix = HardwareAcceptanceMatrix().formal_targets()

    assert matrix == [
        "stm32f1_baremetal",
        "stm32f4_baremetal",
        "stm32f4_freertos",
        "stm32h7_freertos",
    ]
```

- [ ] **Step 2: Run the acceptance contract test and verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_hardware_acceptance_contract.py::test_hardware_acceptance_matrix_declares_all_formal_v1_targets -v
```

Expected:

```text
FAIL because the formal hardware acceptance contract is not yet encoded
```

- [ ] **Step 3: Add a minimal hardware acceptance matrix contract**

```python
class HardwareAcceptanceMatrix:
    def formal_targets(self) -> list[str]:
        return [
            "stm32f1_baremetal",
            "stm32f4_baremetal",
            "stm32f4_freertos",
            "stm32h7_freertos",
        ]
```

- [ ] **Step 4: Re-run the hardware acceptance test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_hardware_acceptance_contract.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_real_hardware_acceptance_contract.py F:\AI-tool\src\embedded_ai_toolchain\release\hardware_acceptance.py F:\AI-tool\README.md
git commit -m "docs: encode formal real hardware acceptance matrix"
```

## Task 8: Full regression and release readiness checkpoint

**Files:**
- Verify only: existing repository

- [ ] **Step 1: Run the full test suite**

Run:

```powershell
python -m pytest F:\AI-tool\tests -v
```

Expected:

```text
All tests pass with no failing release-gate or callable-surface regressions
```

- [ ] **Step 2: Run the CLI doctor smoke check**

Run:

```powershell
python -m embedded_ai_toolchain.cli doctor
```

Expected:

```text
CLI returns successfully and reports the callable kernel is structurally healthy
```

- [ ] **Step 3: Review the final support-boundary docs against the formal design**

Check:

- `F:\AI-tool\README.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md`
- `F:\AI-tool\docs\superpowers\specs\2026-06-19-embedded-ai-toolchain-v1-final-design.md`

Expected:

```text
formal / experimental / manual-only language matches runtime behavior and release gate expectations
```

- [ ] **Step 4: Commit the final release-readiness checkpoint**

```powershell
git add F:\AI-tool
git commit -m "chore: reach v1 release-readiness checkpoint"
```

## Implementation Order

1. Task 1 because no downstream automation is trustworthy until Phase 0 is truly persistent and hard-gated.
2. Task 2 because explicit layered policy is required before higher-risk automation is safe.
3. Task 3 because review/governor must become authoritative before real execution expansion.
4. Task 4 because diagnosis quality and repair boundaries determine whether the loop is trustworthy.
5. Task 5 because real backend execution must be formalized before release claims.
6. Task 6 because typed artifacts and release gating convert behavior into auditability and shipment criteria.
7. Task 7 because formal hardware acceptance must be encoded explicitly before final release claims.
8. Task 8 because V1 is not complete until the full regression and release checkpoint pass.

## Spec Coverage Review

- Covered: formal ARM-first, STM32-focused, RISC-V-ready platform-kernel positioning.
- Covered: BareMetal and FreeRTOS formal support with three STM32 capability tiers.
- Covered: Phase 0 hard gate, cold-start baseline establishment, and Unknowns Register behavior.
- Covered: layered safety/architecture/scenario/capability/governance/project rule resolution.
- Covered: real review and governor dangerous-action governance.
- Covered: diagnosis and repair bounded by evidence, scope, and stop conditions.
- Covered: OpenOCD, ST-Link, J-Link, serial, and TCP execution path completion via adapter work.
- Covered: typed run record artifacts, formal release gates, and explicit real hardware acceptance matrix.

Known remaining external dependency after this plan:

- Actual board availability and bench execution are still required to satisfy the final release gate. The codebase can implement and enforce the contract, but the final "release-ready" claim still depends on running the formal STM32 hardware matrix in the real environment.
