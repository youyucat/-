# Embedded AI Toolchain Final Gap Closure Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the remaining design-to-implementation gaps so the Claude/Codex-callable V1 embedded toolchain matches the approved architecture at the level of rigor, correctness, and usability required for personal embedded developers.

**Architecture:** Keep the current callable single-kernel Python orchestration model and strengthen the missing control surfaces instead of widening scope. The remaining work is concentrated in three areas: true Phase 0 gating, real governance/review/diagnosis/repair behavior, and explicit support-boundary enforcement so the platform stops pretending where it is only structurally scaffolded.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, local JSON artifacts, existing `tool_entrypoints`, existing plugin skills, existing loop executor, adapter bundles, manifest stores.

---

## Final Gap List

### A. Critical

- Phase 0 intake is not yet a fully structured hard-gate workflow for blocking unknowns and incremental user completion.
- Generation, review, and governor are still placeholder services rather than true governed control planes.
- Diagnosis and repair are still shallow decision services rather than evidence-driven patch-producing loop components.

### B. Important

- Policy/rule layering does not yet implement full effective-rule evaluation from safety through project policy.
- Real adapter execution is still command-centric and lacks preflight target validation and richer recovery semantics.
- Dangerous action governance is present but too small compared with the approved design boundary.

### C. Completeness

- Support matrix outward declaration is still minimal and not exposed as a full formal/experimental/manual-only contract.
- Run record schema is richer but still not yet a full typed artifact contract for every approved design artifact.
- Plugin/skill layer is usable, but still thin and not yet a higher-level orchestration surface for Claude/Codex workflows.

## File Structure

### Create

- `tests/test_intake_gate_failures.py`
- `tests/test_phase0_incremental_completion.py`
- `tests/test_review_governor_enforcement.py`
- `tests/test_real_rule_resolution.py`
- `tests/test_diagnosis_evidence_aggregation.py`
- `tests/test_repair_patch_plan.py`
- `tests/test_support_boundary_contract.py`
- `src/embedded_ai_toolchain/contracts/review.py`
- `src/embedded_ai_toolchain/contracts/governor.py`
- `src/embedded_ai_toolchain/contracts/patch_plan.py`
- `src/embedded_ai_toolchain/diagnosis/evidence_service.py`
- `src/embedded_ai_toolchain/repair/patch_planner.py`
- `src/embedded_ai_toolchain/policy/effective_rules.py`

### Modify

- `src/embedded_ai_toolchain/contracts/intake.py`
- `src/embedded_ai_toolchain/agent_api/intake_api.py`
- `src/embedded_ai_toolchain/intake/service.py`
- `src/embedded_ai_toolchain/intake/session_service.py`
- `src/embedded_ai_toolchain/generation/service.py`
- `src/embedded_ai_toolchain/review/service.py`
- `src/embedded_ai_toolchain/governor/service.py`
- `src/embedded_ai_toolchain/policy/engine.py`
- `src/embedded_ai_toolchain/profile/rule_resolver.py`
- `src/embedded_ai_toolchain/diagnosis/classifier.py`
- `src/embedded_ai_toolchain/diagnosis/service.py`
- `src/embedded_ai_toolchain/repair/service.py`
- `src/embedded_ai_toolchain/adapters/real/bundle.py`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/runtime/run_record.py`
- `src/embedded_ai_toolchain/tool_entrypoints.py`
- `plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md`
- `plugins/embedded-ai-toolchain/skills/embedded-loop/SKILL.md`
- `README.md`

### Existing references to read during execution

- `C:\Users\Administrator\Documents\Codex\2026-06-18\ai-arm-gcc-openocd-tcp-agent\outputs\2026-06-18-embedded-ai-toolchain-v1-design.md`
- `F:\AI-tool\docs\superpowers\plans\2026-06-19-embedded-ai-toolchain-phase3-final-gap-closure.md`
- `F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py`
- `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`
- `F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py`
- `F:\AI-tool\src\embedded_ai_toolchain\repair\service.py`
- `F:\AI-tool\tests\test_agent_api.py`
- `F:\AI-tool\tests\test_executor_mocked_loop.py`

## Task 1: Turn Phase 0 into a real structured hard gate

**Files:**
- Create: `tests/test_intake_gate_failures.py`
- Create: `tests/test_phase0_incremental_completion.py`
- Modify: `src/embedded_ai_toolchain/contracts/intake.py`
- Modify: `src/embedded_ai_toolchain/agent_api/intake_api.py`
- Modify: `src/embedded_ai_toolchain/intake/service.py`
- Modify: `src/embedded_ai_toolchain/intake/session_service.py`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md`

- [ ] **Step 1: Write the failing blocking-unknown intake test**

```python
from pathlib import Path

from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def test_run_intake_returns_structured_stop_when_blocking_unknown_exists(tmp_path: Path) -> None:
    result = run_intake(
        IntakeRequest(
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
    )

    assert result.can_proceed is False
    assert result.blocking_unknown_keys == ["pin_map_complete"]
    assert result.next_action == "resolve_unknowns"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_intake_gate_failures.py::test_run_intake_returns_structured_stop_when_blocking_unknown_exists -v
```

Expected:

```text
FAIL because intake either raises or still returns can_proceed=true
```

- [ ] **Step 3: Write the failing incremental-completion test**

```python
from pathlib import Path

from embedded_ai_toolchain.agent_api.intake_api import run_intake
from embedded_ai_toolchain.contracts.intake import IntakeRequest


def test_run_intake_preserves_unknowns_and_phase0_completion_status(tmp_path: Path) -> None:
    result = run_intake(
        IntakeRequest(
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
                    "key": "tcp_contract",
                    "severity": "warning",
                    "question": "Confirm the TCP verification contract.",
                }
            ],
            baseline_path=None,
        )
    )

    assert result.can_proceed is True
    assert result.phase0["baseline_confirmation"]["requires_establishment"] is True
    assert result.unknowns[0].key == "tcp_contract"
```

- [ ] **Step 4: Run test to verify it fails or exposes missing fields**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_phase0_incremental_completion.py::test_run_intake_preserves_unknowns_and_phase0_completion_status -v
```

Expected:

```text
FAIL because phase0/intake response is not yet rich enough
```

- [ ] **Step 5: Implement minimal intake response contract changes**

```python
# extend IntakeResponse with:
# - blocking_unknown_keys: list[str]
# - next_action: str
# ensure run_intake returns can_proceed=False instead of raising for blocking unknowns
```

- [ ] **Step 6: Re-run both tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_intake_gate_failures.py F:\AI-tool\tests\test_phase0_incremental_completion.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\tests\test_intake_gate_failures.py F:\AI-tool\tests\test_phase0_incremental_completion.py F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py F:\AI-tool\src\embedded_ai_toolchain\intake\service.py F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md
git commit -m "feat: turn phase0 intake into structured hard gate"
```

## Task 2: Replace placeholder generation/review/governor stages with governed runtime behavior

**Files:**
- Create: `tests/test_review_governor_enforcement.py`
- Create: `src/embedded_ai_toolchain/contracts/review.py`
- Create: `src/embedded_ai_toolchain/contracts/governor.py`
- Modify: `src/embedded_ai_toolchain/generation/service.py`
- Modify: `src/embedded_ai_toolchain/review/service.py`
- Modify: `src/embedded_ai_toolchain/governor/service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`

- [ ] **Step 1: Write the failing review-enforcement test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.orchestrator.executor import LoopExecutor
from embedded_ai_toolchain.adapters.mock import MockAdapterBundle
from embedded_ai_toolchain.runtime.run_record import RunRecordWriter


def test_executor_stops_before_build_when_review_returns_must_fix(tmp_path: Path) -> None:
    executor = LoopExecutor(
        MockAdapterBundle(success=True),
        run_record_writer=RunRecordWriter(tmp_path / "records"),
    )
    executor.review_service.review = lambda: {
        "attempted": True,
        "passed": False,
        "risk_level": "high",
        "must_fix": ["interrupt vector mismatch"],
        "rule_hits": ["safety.review.block_flash"],
    }

    result = executor.run()
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert result.final_state == "blocked"
    assert result.next_action == "resolve_review_findings"
    assert payload["review"]["must_fix"] == ["interrupt vector mismatch"]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_review_governor_enforcement.py::test_executor_stops_before_build_when_review_returns_must_fix -v
```

Expected:

```text
FAIL because review output is not currently authoritative
```

- [ ] **Step 3: Implement minimal typed review/governor contracts and executor gate**

```python
# add passed flag to review output
# if review passed is False, executor writes blocked run record and stops before build
```

- [ ] **Step 4: Re-run test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_review_governor_enforcement.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_review_governor_enforcement.py F:\AI-tool\src\embedded_ai_toolchain\contracts\review.py F:\AI-tool\src\embedded_ai_toolchain\contracts\governor.py F:\AI-tool\src\embedded_ai_toolchain\generation\service.py F:\AI-tool\src\embedded_ai_toolchain\review\service.py F:\AI-tool\src\embedded_ai_toolchain\governor\service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py
git commit -m "feat: enforce non-placeholder review and governor gates"
```

## Task 3: Make rule resolution real and bind it to effective profiles

**Files:**
- Create: `tests/test_real_rule_resolution.py`
- Create: `src/embedded_ai_toolchain/policy/effective_rules.py`
- Modify: `src/embedded_ai_toolchain/policy/engine.py`
- Modify: `src/embedded_ai_toolchain/profile/rule_resolver.py`
- Modify: `src/embedded_ai_toolchain/profile/effective_profile.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing layered-rule test**

```python
from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_engine_prefers_safety_over_governance_relaxation() -> None:
    decision = PolicyEngine().allow_action(
        action="execute_loop",
        scenario_rules={"execute_loop": True, "scenario_supported": True},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "full_auto", "execute_loop": True},
    )

    assert decision.allowed is True
```

```
# then add a second test in same file where a safety-style block is supplied
# and verify it overrides governance allow
```

- [ ] **Step 2: Run test to verify current rule layering is incomplete**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_rule_resolution.py -v
```

Expected:

```text
FAIL because no explicit effective layered rule contract exists
```

- [ ] **Step 3: Add minimal effective-rule composition utility**

```python
# create a small typed helper that records:
# - action
# - evaluated layers
# - winning layer
# - allowed
# - reason
```

- [ ] **Step 4: Wire PolicyEngine to use it**

```python
# keep current behavior where possible but return decisions from explicit layer evaluation
```

- [ ] **Step 5: Re-run test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_real_rule_resolution.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\tests\test_real_rule_resolution.py F:\AI-tool\src\embedded_ai_toolchain\policy\effective_rules.py F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py F:\AI-tool\src\embedded_ai_toolchain\profile\rule_resolver.py F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py F:\AI-tool\README.md
git commit -m "feat: bind policy decisions to explicit layered rule resolution"
```

## Task 4: Upgrade diagnosis from string matching to evidence aggregation

**Files:**
- Create: `tests/test_diagnosis_evidence_aggregation.py`
- Create: `src/embedded_ai_toolchain/diagnosis/evidence_service.py`
- Modify: `src/embedded_ai_toolchain/diagnosis/classifier.py`
- Modify: `src/embedded_ai_toolchain/diagnosis/service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`

- [ ] **Step 1: Write the failing evidence-aggregation test**

```python
from embedded_ai_toolchain.diagnosis.service import DiagnosisService
from embedded_ai_toolchain.adapters.base import StepResult


def test_diagnosis_service_includes_multiple_evidence_inputs_in_summary() -> None:
    result = DiagnosisService().diagnose(
        timeline=[
            {"state": "build", "ok": True, "detail": "build ok"},
            {"state": "flash", "ok": True, "detail": "flash ok"},
            {"state": "verify", "ok": False, "detail": "tcp timeout"},
        ],
        verify_result=StepResult(False, "tcp timeout"),
    )

    assert "tcp timeout" in result.summary
    assert result.technical_category == "tcp_verification"
```

- [ ] **Step 2: Run test to verify current diagnosis remains too shallow**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_evidence_aggregation.py -v
```

Expected:

```text
FAIL because diagnosis summary and evidence composition are not yet explicit enough
```

- [ ] **Step 3: Add minimal evidence service and richer summary generation**

```python
# evidence service should aggregate:
# - failed verify detail
# - last successful stages
# - pipeline stage
```

- [ ] **Step 4: Re-run test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_diagnosis_evidence_aggregation.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_diagnosis_evidence_aggregation.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\evidence_service.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\classifier.py F:\AI-tool\src\embedded_ai_toolchain\diagnosis\service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py
git commit -m "feat: aggregate diagnosis evidence beyond string matching"
```

## Task 5: Upgrade repair into patch-plan-producing governed behavior

**Files:**
- Create: `tests/test_repair_patch_plan.py`
- Create: `src/embedded_ai_toolchain/contracts/patch_plan.py`
- Create: `src/embedded_ai_toolchain/repair/patch_planner.py`
- Modify: `src/embedded_ai_toolchain/repair/service.py`
- Modify: `src/embedded_ai_toolchain/contracts/repair.py`
- Modify: `src/embedded_ai_toolchain/agent_api/repair_api.py`

- [ ] **Step 1: Write the failing repair patch-plan test**

```python
from embedded_ai_toolchain.agent_api.repair_api import run_repair
from embedded_ai_toolchain.contracts.repair import RepairRequest


def test_run_repair_returns_patch_plan_metadata() -> None:
    result = run_repair(
        RepairRequest(
            diagnosis_category="verification",
            diagnosis_summary="tcp timeout after boot",
            diagnosis_source_detail="tcp timeout",
            repair_cycle_count=0,
            max_repair_cycles=1,
            allowed_scope=["verify_config"],
        )
    )

    assert result.patch_plan["allowed_scope"] == ["verify_config"]
    assert result.patch_plan["risk_level"] in {"low", "medium", "high"}
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_repair_patch_plan.py -v
```

Expected:

```text
FAIL because repair response has no patch-plan structure
```

- [ ] **Step 3: Add minimal patch-plan contract and planner**

```python
# patch plan should include:
# - allowed_scope
# - intended_change
# - risk_level
```

- [ ] **Step 4: Wire repair API to return it**

```python
# keep existing repair semantics
# add patch_plan to response
```

- [ ] **Step 5: Re-run test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_repair_patch_plan.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\tests\test_repair_patch_plan.py F:\AI-tool\src\embedded_ai_toolchain\contracts\patch_plan.py F:\AI-tool\src\embedded_ai_toolchain\repair\patch_planner.py F:\AI-tool\src\embedded_ai_toolchain\repair\service.py F:\AI-tool\src\embedded_ai_toolchain\contracts\repair.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\repair_api.py
git commit -m "feat: return governed repair patch plans"
```

## Task 6: Make support boundaries explicit for Claude/Codex callers

**Files:**
- Create: `tests/test_support_boundary_contract.py`
- Modify: `src/embedded_ai_toolchain/tool_entrypoints.py`
- Modify: `README.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-loop/SKILL.md`

- [ ] **Step 1: Write the failing support-boundary contract test**

```python
from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_support_boundary_for_unknown_chip_is_not_formal() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="UNKNOWN-CHIP",
    )

    assert profile["chip_support_level"] != "formal"
```

```
# add one more test that README/skill text explicitly references formal vs experimental support
```

- [ ] **Step 2: Run test to verify boundary language or contract is still incomplete**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_boundary_contract.py -v
```

Expected:

```text
FAIL because support-boundary contract is not fully asserted yet
```

- [ ] **Step 3: Tighten README and skill surface**

```text
Add explicit caller-facing support declarations:
- formal support
- experimental support
- blocked/manual-only
```

- [ ] **Step 4: Re-run test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_boundary_contract.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\tests\test_support_boundary_contract.py F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py F:\AI-tool\README.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md
git commit -m "docs: expose formal and experimental support boundaries"
```

## Implementation Order

1. Task 1 first because wrong intake gating invalidates all downstream automation.
2. Task 2 second because placeholder review/governor weakens every later success claim.
3. Task 3 third because explicit layered policy decisions are needed before stronger repair behavior is safe.
4. Task 4 fourth because richer diagnosis must exist before repair sophistication increases.
5. Task 5 fifth because patch-planned repair depends on the stronger diagnosis and policy surfaces.
6. Task 6 last because support-boundary exposure should reflect the stabilized runtime behavior rather than guess ahead.

## Spec Coverage Review

- Covered: Phase 0 hard gate, unknowns register behavior, and structured user-facing stop conditions.
- Covered: non-placeholder review/governor enforcement inside the main loop.
- Covered: explicit rule-layer decision model instead of partial ad-hoc policy evaluation.
- Covered: richer diagnosis evidence handling and repair patch-plan production.
- Covered: Claude/Codex-facing support-boundary contract clarification.

Known remaining gap after this plan:
- This plan still does not attempt a distributed multi-process agent scheduler. It keeps the approved V1 single-kernel callable architecture and only closes the correctness gaps inside that architecture.
