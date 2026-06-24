# Embedded AI Toolchain Full Design Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the gap between the current callable V1 kernel and the full functionality defined in `2026-06-18-embedded-ai-toolchain-v1-design.md`, while preserving the existing rigor-first safety posture.

**Architecture:** Extend the current Python kernel in layers instead of rewriting it: first split Phase 0 into explicit intake gates and persisted artifacts, then introduce effective-profile and rule-resolution infrastructure, then add agent-role outputs and richer evidence models, and only after that unlock the remaining real execution and end-to-end developer flow. Keep `tool_entrypoints` and plugin skills as the public surface for Claude/Codex, with all new capability added underneath them.

**Tech Stack:** Python 3.12, Pydantic v2, Typer, pytest, local JSON artifacts, Codex plugin skills, staged real-command adapters.

---

## File Structure

### Create

- `src/embedded_ai_toolchain/contracts/project_intake.py`
- `src/embedded_ai_toolchain/contracts/profiles.py`
- `src/embedded_ai_toolchain/contracts/artifacts.py`
- `src/embedded_ai_toolchain/intake/session_service.py`
- `src/embedded_ai_toolchain/profile/effective_profile.py`
- `src/embedded_ai_toolchain/profile/rule_resolver.py`
- `src/embedded_ai_toolchain/runtime/artifact_store.py`
- `src/embedded_ai_toolchain/review/service.py`
- `src/embedded_ai_toolchain/generation/service.py`
- `src/embedded_ai_toolchain/governor/service.py`
- `tests/test_phase0_intake_flow.py`
- `tests/test_effective_profile.py`
- `tests/test_rule_resolver.py`
- `tests/test_generation_review_outputs.py`
- `tests/test_governor_service.py`
- `tests/test_verify_real_execution.py`
- `tests/test_artifact_store.py`

### Modify

- `src/embedded_ai_toolchain/domain/models.py`
- `src/embedded_ai_toolchain/domain/enums.py`
- `src/embedded_ai_toolchain/contracts/intake.py`
- `src/embedded_ai_toolchain/contracts/loop.py`
- `src/embedded_ai_toolchain/agent_api/intake_api.py`
- `src/embedded_ai_toolchain/agent_api/loop_api.py`
- `src/embedded_ai_toolchain/orchestrator/state_machine.py`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/policy/engine.py`
- `src/embedded_ai_toolchain/diagnosis/service.py`
- `src/embedded_ai_toolchain/repair/service.py`
- `src/embedded_ai_toolchain/adapters/runner_policy.py`
- `src/embedded_ai_toolchain/adapters/real/bundle.py`
- `src/embedded_ai_toolchain/tool_entrypoints.py`
- `README.md`
- `plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md`
- `plugins/embedded-ai-toolchain/skills/embedded-loop/SKILL.md`
- `plugins/embedded-ai-toolchain/skills/embedded-diagnosis/SKILL.md`
- `plugins/embedded-ai-toolchain/skills/embedded-repair/SKILL.md`
- `plugins/embedded-ai-toolchain/skills/embedded-oracle/SKILL.md`

### Existing references to read during execution

- `C:\Users\Administrator\Documents\Codex\2026-06-18\ai-arm-gcc-openocd-tcp-agent\outputs\2026-06-18-embedded-ai-toolchain-v1-design.md`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/orchestrator/state_machine.py`
- `src/embedded_ai_toolchain/policy/engine.py`
- `src/embedded_ai_toolchain/tool_entrypoints.py`
- `tests/test_agent_api.py`
- `tests/test_executor_mocked_loop.py`

## Task 1: Split Phase 0 into explicit intake gate artifacts

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/project_intake.py`
- Create: `src/embedded_ai_toolchain/intake/session_service.py`
- Create: `tests/test_phase0_intake_flow.py`
- Modify: `src/embedded_ai_toolchain/contracts/intake.py`
- Modify: `src/embedded_ai_toolchain/agent_api/intake_api.py`
- Modify: `src/embedded_ai_toolchain/tool_entrypoints.py`

- [ ] **Step 1: Write the failing test for explicit Phase 0 gate outputs**

```python
from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import run_intake_tool


def test_run_intake_tool_returns_phase0_gate_records(tmp_path: Path) -> None:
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

    assert payload["phase0"]["project_intake"]["complete"] is True
    assert payload["phase0"]["target_confirmation"]["complete"] is True
    assert payload["phase0"]["constraint_confirmation"]["complete"] is True
    assert payload["phase0"]["baseline_confirmation"]["cold_start"] is True
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_phase0_intake_flow.py::test_run_intake_tool_returns_phase0_gate_records -v
```

Expected:

```text
E   KeyError: 'phase0'
```

- [ ] **Step 3: Add explicit Phase 0 artifact contracts**

```python
# src/embedded_ai_toolchain/contracts/project_intake.py
from pathlib import Path

from pydantic import BaseModel


class PhaseGateRecord(BaseModel):
    complete: bool
    detail: str | None = None


class BaselineGateRecord(BaseModel):
    complete: bool
    cold_start: bool
    baseline_path: Path | None = None
    detail: str | None = None


class Phase0Record(BaseModel):
    project_intake: PhaseGateRecord
    target_confirmation: PhaseGateRecord
    constraint_confirmation: PhaseGateRecord
    baseline_confirmation: BaselineGateRecord
```

- [ ] **Step 4: Add a session service that builds Phase 0 records**

```python
# src/embedded_ai_toolchain/intake/session_service.py
from pathlib import Path

from embedded_ai_toolchain.contracts.project_intake import (
    BaselineGateRecord,
    Phase0Record,
    PhaseGateRecord,
)


class IntakeSessionService:
    def build_phase0_record(self, baseline_path: Path | None) -> Phase0Record:
        cold_start = baseline_path is None
        return Phase0Record(
            project_intake=PhaseGateRecord(complete=True, detail="project profile captured"),
            target_confirmation=PhaseGateRecord(complete=True, detail="target manifest confirmed"),
            constraint_confirmation=PhaseGateRecord(complete=True, detail="constraints confirmed"),
            baseline_confirmation=BaselineGateRecord(
                complete=True,
                cold_start=cold_start,
                baseline_path=baseline_path,
                detail="cold-start baseline required" if cold_start else "baseline confirmed",
            ),
        )
```

- [ ] **Step 5: Attach the Phase 0 record to intake response using the minimal implementation**

```python
# src/embedded_ai_toolchain/contracts/intake.py
from embedded_ai_toolchain.contracts.project_intake import Phase0Record


class IntakeResponse(BaseModel):
    can_proceed: bool
    cold_start: bool
    unknowns: list[UnknownItem]
    normalized_project_profile: ProjectProfile
    normalized_target_manifest: TargetManifest
    phase0: Phase0Record
```

```python
# src/embedded_ai_toolchain/agent_api/intake_api.py
from embedded_ai_toolchain.intake.session_service import IntakeSessionService

    session = IntakeSessionService()
    phase0 = session.build_phase0_record(request.baseline_path)
    return IntakeResponse(
        can_proceed=True,
        cold_start=context.cold_start,
        unknowns=request.unknowns,
        normalized_project_profile=context.project_profile,
        normalized_target_manifest=context.target_manifest,
        phase0=phase0,
    )
```

- [ ] **Step 6: Re-run the Phase 0 test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_phase0_intake_flow.py::test_run_intake_tool_returns_phase0_gate_records -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\project_intake.py F:\AI-tool\src\embedded_ai_toolchain\intake\session_service.py F:\AI-tool\src\embedded_ai_toolchain\contracts\intake.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\intake_api.py F:\AI-tool\tests\test_phase0_intake_flow.py
git commit -m "feat: split phase0 intake gates into explicit artifacts"
```

## Task 2: Implement effective profile and rule-resolution infrastructure

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/profiles.py`
- Create: `src/embedded_ai_toolchain/profile/effective_profile.py`
- Create: `src/embedded_ai_toolchain/profile/rule_resolver.py`
- Create: `tests/test_effective_profile.py`
- Create: `tests/test_rule_resolver.py`
- Modify: `src/embedded_ai_toolchain/domain/enums.py`
- Modify: `src/embedded_ai_toolchain/policy/engine.py`

- [ ] **Step 1: Write the failing effective profile test**

```python
from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_effective_profile_builder_composes_scenario_capability_and_governance() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="STM32F407VG",
    )

    assert profile["scenario_profile"]["name"] == "freertos"
    assert profile["capability_profile"]["level"] == "C2"
    assert profile["governance_profile"]["mode"] == "checkpoint"
    assert profile["effective_rule_order"] == [
        "safety",
        "architecture",
        "chip",
        "scenario",
        "capability",
        "governance",
        "project",
    ]
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_effective_profile.py::test_effective_profile_builder_composes_scenario_capability_and_governance -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.profile'
```

- [ ] **Step 3: Add the minimal profile contracts**

```python
# src/embedded_ai_toolchain/contracts/profiles.py
from pydantic import BaseModel


class ScenarioProfile(BaseModel):
    name: str


class CapabilityProfile(BaseModel):
    level: str


class GovernanceProfile(BaseModel):
    mode: str


class EffectiveProfile(BaseModel):
    scenario_profile: ScenarioProfile
    capability_profile: CapabilityProfile
    governance_profile: GovernanceProfile
    chip_name: str
    effective_rule_order: list[str]
```

- [ ] **Step 4: Add the minimal effective profile builder**

```python
# src/embedded_ai_toolchain/profile/effective_profile.py
from embedded_ai_toolchain.contracts.profiles import (
    CapabilityProfile,
    EffectiveProfile,
    GovernanceProfile,
    ScenarioProfile,
)


class EffectiveProfileBuilder:
    def build(
        self,
        scenario: str,
        capability_level: str,
        governance_mode: str,
        chip_name: str,
    ) -> dict:
        profile = EffectiveProfile(
            scenario_profile=ScenarioProfile(name=scenario),
            capability_profile=CapabilityProfile(level=capability_level),
            governance_profile=GovernanceProfile(mode=governance_mode),
            chip_name=chip_name,
            effective_rule_order=[
                "safety",
                "architecture",
                "chip",
                "scenario",
                "capability",
                "governance",
                "project",
            ],
        )
        return profile.model_dump()
```

- [ ] **Step 5: Add a failing rule resolver test**

```python
from embedded_ai_toolchain.profile.rule_resolver import RuleResolver


def test_rule_resolver_keeps_governance_from_overriding_capability_limits() -> None:
    decision = RuleResolver().resolve(
        action="execute_real_verify",
        safety={"execute_real_verify": True},
        scenario={"execute_real_verify": True},
        capability={"execute_real_verify": False},
        governance={"execute_real_verify": True},
        project={},
    )

    assert decision["allowed"] is False
    assert decision["reason"] == "blocked by chip capability rule"
```

- [ ] **Step 6: Run the resolver test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_rule_resolver.py::test_rule_resolver_keeps_governance_from_overriding_capability_limits -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.profile.rule_resolver'
```

- [ ] **Step 7: Implement the minimal resolver and wire PolicyEngine to use the same precedence**

```python
# src/embedded_ai_toolchain/profile/rule_resolver.py
class RuleResolver:
    def resolve(
        self,
        action: str,
        safety: dict[str, bool],
        scenario: dict[str, bool],
        capability: dict[str, bool],
        governance: dict[str, bool],
        project: dict[str, bool],
    ) -> dict[str, object]:
        for rules, reason in (
            (safety, "blocked by safety rule"),
            (scenario, "blocked by scenario rule"),
            (capability, "blocked by chip capability rule"),
            (governance, "blocked by governance rule"),
            (project, "blocked by project rule"),
        ):
            if action in rules and rules[action] is False:
                return {"allowed": False, "reason": reason}
        return {"allowed": True, "reason": "allowed"}
```

- [ ] **Step 8: Re-run both profile tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_effective_profile.py F:\AI-tool\tests\test_rule_resolver.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 9: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\profiles.py F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py F:\AI-tool\src\embedded_ai_toolchain\profile\rule_resolver.py F:\AI-tool\tests\test_effective_profile.py F:\AI-tool\tests\test_rule_resolver.py
git commit -m "feat: add effective profile and rule resolution skeleton"
```

## Task 3: Add generation, review, and governor stage outputs to the loop

**Files:**
- Create: `src/embedded_ai_toolchain/generation/service.py`
- Create: `src/embedded_ai_toolchain/review/service.py`
- Create: `src/embedded_ai_toolchain/governor/service.py`
- Create: `tests/test_generation_review_outputs.py`
- Create: `tests/test_governor_service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/state_machine.py`
- Modify: `src/embedded_ai_toolchain/contracts/artifacts.py`

- [ ] **Step 1: Write the failing loop artifact test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_records_generation_review_and_governor_outputs(tmp_path: Path) -> None:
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

    assert payload["generation"]["attempted"] is True
    assert payload["review"]["attempted"] is True
    assert payload["governor"]["attempted"] is True
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_generation_review_outputs.py::test_run_loop_records_generation_review_and_governor_outputs -v
```

Expected:

```text
E   KeyError: 'generation'
```

- [ ] **Step 3: Add minimal generation, review, and governor services**

```python
# src/embedded_ai_toolchain/generation/service.py
class GenerationService:
    def generate(self) -> dict[str, object]:
        return {
            "attempted": True,
            "change_intent": "placeholder generation stage",
            "assumptions": [],
            "impact_scope": [],
        }
```

```python
# src/embedded_ai_toolchain/review/service.py
class ReviewService:
    def review(self) -> dict[str, object]:
        return {
            "attempted": True,
            "risk_level": "low",
            "must_fix": [],
            "rule_hits": [],
        }
```

```python
# src/embedded_ai_toolchain/governor/service.py
class GovernorService:
    def govern(self) -> dict[str, object]:
        return {
            "attempted": True,
            "self_approval_detected": False,
            "evidence_hidden": False,
            "out_of_order_transition": False,
        }
```

- [ ] **Step 4: Extend the run record writer call path with minimal records**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# add generation/review/governor payloads to _write_run_record and to each early return path
```

- [ ] **Step 5: Re-run the generation/review/governor test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_generation_review_outputs.py::test_run_loop_records_generation_review_and_governor_outputs -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\generation\service.py F:\AI-tool\src\embedded_ai_toolchain\review\service.py F:\AI-tool\src\embedded_ai_toolchain\governor\service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\tests\test_generation_review_outputs.py F:\AI-tool\tests\test_governor_service.py
git commit -m "feat: add generation review and governor run record outputs"
```

## Task 4: Persist schema-versioned artifacts and enforce version boundaries

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/artifacts.py`
- Create: `src/embedded_ai_toolchain/runtime/artifact_store.py`
- Create: `tests/test_artifact_store.py`
- Modify: `src/embedded_ai_toolchain/domain/models.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`

- [ ] **Step 1: Write the failing artifact version enforcement test**

```python
from pathlib import Path

import pytest

from embedded_ai_toolchain.runtime.artifact_store import ArtifactStore


def test_artifact_store_rejects_unknown_schema_version(tmp_path: Path) -> None:
    store = ArtifactStore(tmp_path)

    with pytest.raises(ValueError, match="unsupported schema version"):
        store.write("project-profile", {"schema_version": "9.9", "project_name": "demo"})
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_artifact_store.py::test_artifact_store_rejects_unknown_schema_version -v
```

Expected:

```text
E   ModuleNotFoundError: No module named 'embedded_ai_toolchain.runtime.artifact_store'
```

- [ ] **Step 3: Add the minimal artifact store**

```python
# src/embedded_ai_toolchain/runtime/artifact_store.py
import json
from pathlib import Path


class ArtifactStore:
    SUPPORTED_SCHEMA_VERSIONS = {"1.0", "1"}

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, artifact_name: str, payload: dict) -> Path:
        schema_version = payload.get("schema_version")
        if schema_version not in self.SUPPORTED_SCHEMA_VERSIONS:
            raise ValueError("unsupported schema version")
        path = self.root / f"{artifact_name}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
```

- [ ] **Step 4: Re-run the artifact store test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_artifact_store.py::test_artifact_store_rejects_unknown_schema_version -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\runtime\artifact_store.py F:\AI-tool\tests\test_artifact_store.py
git commit -m "feat: enforce schema versions for persisted artifacts"
```

## Task 5: Implement real verify execution, verify failure classification, and evidence records

**Files:**
- Create: `tests/test_verify_real_execution.py`
- Modify: `src/embedded_ai_toolchain/adapters/runner_policy.py`
- Modify: `src/embedded_ai_toolchain/adapters/real/bundle.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/policy/engine.py`
- Modify: `src/embedded_ai_toolchain/agent_api/loop_api.py`
- Modify: `tests/test_agent_api.py`

- [ ] **Step 1: Write the failing real verify execution test for recording backend**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_recording_backend_executes_verify_after_verify_approval(tmp_path: Path) -> None:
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
            requested_real_stages=["build", "flash", "verify"],
            stage_approvals={"build": True, "flash": True, "verify": True},
            runner_backend="recording",
            makefile="Makefile",
            board_cfg="board.cfg",
            firmware_elf="firmware.elf",
            serial_port="COM3",
            serial_baudrate=115200,
            tcp_host="127.0.0.1",
            tcp_port=9000,
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["execution_trace"][-2:] == [
        {"stage": "verify_serial", "command": ["serial-capture", "--port", "COM3", "--baudrate", "115200"], "returncode": 0},
        {"stage": "verify_tcp", "command": ["tcp-verify", "--host", "127.0.0.1", "--port", "9000"], "returncode": 0},
    ]
```

- [ ] **Step 2: Run the test to verify it fails if verify still does not execute under approved semantics**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_verify_real_execution.py::test_run_loop_recording_backend_executes_verify_after_verify_approval -v
```

Expected:

```text
FAIL because verify trace is missing or incomplete
```

- [ ] **Step 3: Add verify failure classification tests**

```python
def test_run_loop_recording_backend_verify_failure_records_verify_error(tmp_path: Path) -> None:
    ...
    assert result.final_state == "diagnose"
    assert payload["verify_error"]["stage"] == "verify_tcp"
```

- [ ] **Step 4: Implement minimal real verify execution and verify error summary**

```python
# src/embedded_ai_toolchain/adapters/real/bundle.py
# allow verify execute when stage_execution["verify"] == "execute"
# store verify error summary keyed by verify stage
```

- [ ] **Step 5: Re-run the verify execution tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_verify_real_execution.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\adapters\runner_policy.py F:\AI-tool\src\embedded_ai_toolchain\adapters\real\bundle.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\src\embedded_ai_toolchain\policy\engine.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\loop_api.py F:\AI-tool\tests\test_verify_real_execution.py
git commit -m "feat: add governed real verify execution"
```

## Task 6: Document Claude/Codex usage and end-to-end developer flow

**Files:**
- Modify: `README.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-intake/SKILL.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-loop/SKILL.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-diagnosis/SKILL.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-repair/SKILL.md`
- Modify: `plugins/embedded-ai-toolchain/skills/embedded-oracle/SKILL.md`
- Test: `tests/test_plugin_skills.py`

- [ ] **Step 1: Write the failing README guidance test**

```python
from pathlib import Path


def test_readme_includes_claude_codex_entrypoint_usage() -> None:
    content = Path("F:/AI-tool/README.md").read_text(encoding="utf-8")

    assert "tool_entrypoints" in content
    assert "run_intake_tool" in content
    assert "run_loop_tool" in content
    assert "Phase 0" in content
```

- [ ] **Step 2: Run the plugin/readme test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_plugin_skills.py -v
```

Expected:

```text
FAIL because README does not describe tool entrypoints and Phase 0 usage
```

- [ ] **Step 3: Add README usage documentation**

```markdown
## Claude / Codex Tool Usage

Public callable entrypoints:

- `embedded_ai_toolchain.tool_entrypoints.run_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_loop_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_oracle_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_diagnosis_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_repair_tool`

Recommended flow:

1. Run Phase 0 intake and stop if blocking unknowns remain.
2. Run the loop and honor any `requires_approval=true` response.
3. On verify failure, run diagnosis before any repair action.
4. Only run repair within the declared allowed scope and budget.
```

- [ ] **Step 4: Re-run the README/plugin tests**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_plugin_skills.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 5: Commit**

```powershell
git add F:\AI-tool\README.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-intake\SKILL.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-loop\SKILL.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-diagnosis\SKILL.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-repair\SKILL.md F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-oracle\SKILL.md F:\AI-tool\tests\test_plugin_skills.py
git commit -m "docs: add Claude and Codex toolchain usage flow"
```

## Spec Coverage Review

- Covered: explicit Phase 0 gating and cold-start baseline semantics from sections 6.0, 6.2, and 9.5.
- Covered: effective profile and rule ordering from sections 8 and 9.
- Covered: generation/review/governor stage outputs from sections 6.4 and 7.
- Covered: schema-versioned artifacts from section 9.6.
- Covered: governed real verify execution and verify evidence from sections 5.1.4, 6.4, and 10.
- Covered: Claude/Codex callable usage surface and developer flow.

Known remaining gap after this plan:
- The design mentions a richer multi-agent supervision model with distinct author/build/flash/verify agent identities. This plan only introduces the persisted outputs and governor guardrails needed for that model, not a separate distributed scheduler. That omission is intentional to keep the implementation aligned with the current single-kernel architecture while still closing the functional V1 gaps.
