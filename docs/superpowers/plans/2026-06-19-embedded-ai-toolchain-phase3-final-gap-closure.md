# Embedded AI Toolchain Phase 3 Final Gap Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the remaining final-design gaps after Phase 2 by adding explicit runtime agent identities, Oracle/baseline reconfirmation governance, recovery integration into the loop, richer support-matrix data, and rollback-oriented repair semantics.

**Architecture:** Keep the current single-kernel Python orchestrator, but formalize the missing control planes that the design still requires. Phase 3 introduces typed runtime identities and handoff records for the circular supervision model, upgrades Oracle changes into governed artifacts that can force baseline reconfirmation, integrates recovery actions into executor control flow instead of keeping them as passive services, and adds rollback-aware repair attempts tied to snapshots and support-matrix metadata.

**Tech Stack:** Python 3.12, Pydantic v2, pytest, local JSON artifacts, existing `tool_entrypoints`, existing loop executor, local snapshot records, typed runtime metadata.

---

## File Structure

### Create

- `src/embedded_ai_toolchain/contracts/runtime_agents.py`
- `src/embedded_ai_toolchain/contracts/oracle_governance.py`
- `src/embedded_ai_toolchain/contracts/support_matrix.py`
- `src/embedded_ai_toolchain/contracts/rollback.py`
- `src/embedded_ai_toolchain/orchestrator/runtime_agents.py`
- `src/embedded_ai_toolchain/oracle/reconfirmation_service.py`
- `src/embedded_ai_toolchain/profile/support_matrix.py`
- `src/embedded_ai_toolchain/runtime/rollback_store.py`
- `tests/test_runtime_agent_chain.py`
- `tests/test_oracle_reconfirmation.py`
- `tests/test_recovery_integration.py`
- `tests/test_support_matrix_profiles.py`
- `tests/test_rollback_semantics.py`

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
- `src/embedded_ai_toolchain/agent_api/repair_api.py`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/oracle/service.py`
- `src/embedded_ai_toolchain/policy/engine.py`
- `src/embedded_ai_toolchain/profile/effective_profile.py`
- `src/embedded_ai_toolchain/profile/rule_resolver.py`
- `src/embedded_ai_toolchain/repair/service.py`
- `src/embedded_ai_toolchain/runtime/run_record.py`
- `src/embedded_ai_toolchain/safety/recovery_service.py`
- `src/embedded_ai_toolchain/tool_entrypoints.py`
- `README.md`

### Existing references to read during execution

- `C:\Users\Administrator\Documents\Codex\2026-06-18\ai-arm-gcc-openocd-tcp-agent\outputs\2026-06-18-embedded-ai-toolchain-v1-design.md`
- `F:\AI-tool\docs\superpowers\plans\2026-06-19-embedded-ai-toolchain-phase2-gap-closure.md`
- `src/embedded_ai_toolchain/orchestrator/executor.py`
- `src/embedded_ai_toolchain/oracle/service.py`
- `src/embedded_ai_toolchain/profile/effective_profile.py`
- `src/embedded_ai_toolchain/runtime/run_record.py`
- `tests/test_agent_api.py`
- `tests/test_executor_mocked_loop.py`

## Task 1: Add explicit runtime agent identities and circular supervision records

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/runtime_agents.py`
- Create: `src/embedded_ai_toolchain/orchestrator/runtime_agents.py`
- Create: `tests/test_runtime_agent_chain.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing runtime-agent chain test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_records_runtime_agent_chain_for_verify_repair_cycle(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=False,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["runtime_agents"][0]["role"] == "reviewer"
    assert payload["runtime_agents"][-1]["role"] in {"diagnosis", "repair"}
    assert payload["supervision_chain"] == [
        "author",
        "reviewer",
        "builder",
        "flasher",
        "verifier",
        "diagnosis",
        "repair",
        "reviewer",
    ]
```

- [ ] **Step 2: Run the runtime-agent test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_runtime_agent_chain.py::test_run_loop_records_runtime_agent_chain_for_verify_repair_cycle -v
```

Expected:

```text
FAIL because runtime_agents or supervision_chain is missing
```

- [ ] **Step 3: Add runtime-agent contracts**

```python
# src/embedded_ai_toolchain/contracts/runtime_agents.py
from pydantic import BaseModel


class RuntimeAgentRecord(BaseModel):
    role: str
    decision: str


class SupervisionChainRecord(BaseModel):
    sequence: list[str]
```

- [ ] **Step 4: Add runtime-agent projection helper**

```python
# src/embedded_ai_toolchain/orchestrator/runtime_agents.py
class RuntimeAgentProjector:
    def from_timeline(self, timeline: list[dict[str, str | bool]]) -> list[dict[str, str]]:
        role_map = {
            "review": "reviewer",
            "build": "builder",
            "flash": "flasher",
            "verify": "verifier",
            "repair": "repair",
        }
        return [
            {"role": role_map.get(str(item["state"]), str(item["state"])), "decision": str(item["detail"])}
            for item in timeline
        ]
```

- [ ] **Step 5: Extend run record writing in executor**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# add runtime_agents and supervision_chain fields to _write_run_record
# derive them from timeline before final write
```

- [ ] **Step 6: Re-run the runtime-agent chain test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_runtime_agent_chain.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\runtime_agents.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\runtime_agents.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\tests\test_runtime_agent_chain.py F:\AI-tool\README.md
git commit -m "feat: record runtime agent supervision chain"
```

## Task 2: Govern Oracle changes and force baseline reconfirmation when the standard changes

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/oracle_governance.py`
- Create: `src/embedded_ai_toolchain/oracle/reconfirmation_service.py`
- Create: `tests/test_oracle_reconfirmation.py`
- Modify: `src/embedded_ai_toolchain/contracts/oracle.py`
- Modify: `src/embedded_ai_toolchain/oracle/service.py`
- Modify: `src/embedded_ai_toolchain/agent_api/oracle_api.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`

- [ ] **Step 1: Write the failing Oracle reconfirmation test**

```python
from embedded_ai_toolchain.agent_api.oracle_api import run_oracle
from embedded_ai_toolchain.contracts.oracle import OracleRequest


def test_run_oracle_requires_reconfirmation_when_oracle_version_changes() -> None:
    result = run_oracle(
        OracleRequest(
            require_approval=True,
            changed=True,
        )
    )

    assert result.may_update is True
    assert result.requires_baseline_reconfirmation is True
    assert result.next_action == "reconfirm_baseline"
```

- [ ] **Step 2: Run the Oracle reconfirmation test to verify it fails if governance is not explicit enough**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_oracle_reconfirmation.py::test_run_oracle_requires_reconfirmation_when_oracle_version_changes -v
```

Expected:

```text
FAIL or missing richer reconfirmation payload
```

- [ ] **Step 3: Add Oracle governance contracts**

```python
# src/embedded_ai_toolchain/contracts/oracle_governance.py
from pydantic import BaseModel


class OracleGovernanceRecord(BaseModel):
    changed: bool
    requires_approval: bool
    requires_baseline_reconfirmation: bool
```

- [ ] **Step 4: Add reconfirmation service**

```python
# src/embedded_ai_toolchain/oracle/reconfirmation_service.py
class OracleReconfirmationService:
    def evaluate(self, changed: bool, require_approval: bool) -> dict[str, object]:
        return {
            "changed": changed,
            "requires_approval": require_approval,
            "requires_baseline_reconfirmation": changed,
        }
```

- [ ] **Step 5: Extend Oracle API response and run record payload**

```python
# src/embedded_ai_toolchain/oracle/service.py
# use OracleReconfirmationService to build the decision instead of ad-hoc booleans
```

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# add oracle_governance field into run record when oracle_definition is present
```

- [ ] **Step 6: Re-run the Oracle reconfirmation test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_oracle_reconfirmation.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 7: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\oracle_governance.py F:\AI-tool\src\embedded_ai_toolchain\oracle\reconfirmation_service.py F:\AI-tool\src\embedded_ai_toolchain\oracle\service.py F:\AI-tool\src\embedded_ai_toolchain\agent_api\oracle_api.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\tests\test_oracle_reconfirmation.py
git commit -m "feat: govern oracle reconfirmation flow"
```

## Task 3: Integrate recovery actions into executor control flow instead of keeping them passive

**Files:**
- Create: `tests/test_recovery_integration.py`
- Modify: `src/embedded_ai_toolchain/safety/recovery_service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`
- Modify: `src/embedded_ai_toolchain/contracts/loop.py`
- Modify: `src/embedded_ai_toolchain/agent_api/loop_api.py`

- [ ] **Step 1: Write the failing recovery integration test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_run_loop_records_recovery_action_when_repair_is_blocked(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=False,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["recovery"]["action"]
    assert payload["recovery"]["detail"]
```

- [ ] **Step 2: Run the recovery integration test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_recovery_integration.py::test_run_loop_records_recovery_action_when_repair_is_blocked -v
```

Expected:

```text
FAIL because recovery is not written into the run record from the executor path
```

- [ ] **Step 3: Extend recovery service with incident inference**

```python
# src/embedded_ai_toolchain/safety/recovery_service.py
class RecoveryService:
    def infer_incident(self, final_state: str, diagnosis_category: str | None) -> str:
        if final_state == "diagnose" and diagnosis_category == "verification":
            return "verify_blocked"
        return "generic_retry"
```

- [ ] **Step 4: Wire executor to write recovery records on blocked/diagnose exits**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# when final_state in {"diagnose", "blocked"}:
# - infer incident
# - call RecoveryService.plan(...)
# - include recovery in _write_run_record
```

- [ ] **Step 5: Re-run the recovery integration test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_recovery_integration.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\safety\recovery_service.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\tests\test_recovery_integration.py
git commit -m "feat: integrate recovery actions into executor exits"
```

## Task 4: Datafy support matrix and expose support metadata through effective profiles

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/support_matrix.py`
- Create: `src/embedded_ai_toolchain/profile/support_matrix.py`
- Create: `tests/test_support_matrix_profiles.py`
- Modify: `src/embedded_ai_toolchain/profile/effective_profile.py`
- Modify: `src/embedded_ai_toolchain/contracts/intake.py`
- Modify: `src/embedded_ai_toolchain/domain/models.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing support-matrix profile test**

```python
from embedded_ai_toolchain.profile.effective_profile import EffectiveProfileBuilder


def test_effective_profile_includes_support_levels_for_scenario_and_chip() -> None:
    profile = EffectiveProfileBuilder().build(
        scenario="freertos",
        capability_level="C2",
        governance_mode="checkpoint",
        chip_name="STM32F407VG",
    )

    assert profile["scenario_support_level"] == "formal"
    assert profile["chip_support_level"] in {"formal", "experimental", "unsupported"}
```

- [ ] **Step 2: Run the support-matrix profile test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_matrix_profiles.py::test_effective_profile_includes_support_levels_for_scenario_and_chip -v
```

Expected:

```text
FAIL because support levels are not present in effective profile output
```

- [ ] **Step 3: Add support-matrix contracts and lookup**

```python
# src/embedded_ai_toolchain/contracts/support_matrix.py
from pydantic import BaseModel


class SupportMatrixEntry(BaseModel):
    name: str
    support_level: str
```

```python
# src/embedded_ai_toolchain/profile/support_matrix.py
class SupportMatrix:
    def scenario_level(self, scenario: str) -> str:
        return "formal" if scenario in {"baremetal", "freertos"} else "unsupported"

    def chip_level(self, chip_name: str) -> str:
        if chip_name.startswith("STM32F1") or chip_name.startswith("STM32F4") or chip_name.startswith("STM32H7"):
            return "formal"
        return "experimental"
```

- [ ] **Step 4: Extend effective profile builder**

```python
# src/embedded_ai_toolchain/profile/effective_profile.py
# include scenario_support_level and chip_support_level in returned payload
```

- [ ] **Step 5: Re-run the support-matrix profile test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_support_matrix_profiles.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\support_matrix.py F:\AI-tool\src\embedded_ai_toolchain\profile\support_matrix.py F:\AI-tool\src\embedded_ai_toolchain\profile\effective_profile.py F:\AI-tool\tests\test_support_matrix_profiles.py F:\AI-tool\README.md
git commit -m "feat: expose support matrix metadata in effective profiles"
```

## Task 5: Add rollback-aware repair semantics bound to snapshots and repair attempts

**Files:**
- Create: `src/embedded_ai_toolchain/contracts/rollback.py`
- Create: `src/embedded_ai_toolchain/runtime/rollback_store.py`
- Create: `tests/test_rollback_semantics.py`
- Modify: `src/embedded_ai_toolchain/repair/service.py`
- Modify: `src/embedded_ai_toolchain/orchestrator/executor.py`
- Modify: `src/embedded_ai_toolchain/runtime/run_record.py`
- Modify: `src/embedded_ai_toolchain/contracts/repair.py`

- [ ] **Step 1: Write the failing rollback semantics test**

```python
from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.loop import LoopRequest


def test_failed_repair_attempt_is_marked_for_rollback_metadata(tmp_path: Path) -> None:
    result = run_loop(
        LoopRequest(
            success=False,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
        )
    )

    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert "rolled_back" in payload["repair_attempts"][0]
```

- [ ] **Step 2: Run the rollback test to verify it fails**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_rollback_semantics.py::test_failed_repair_attempt_is_marked_for_rollback_metadata -v
```

Expected:

```text
FAIL because rollback-specific semantics are not stored separately from repair attempts
```

- [ ] **Step 3: Add rollback contracts and store**

```python
# src/embedded_ai_toolchain/contracts/rollback.py
from pydantic import BaseModel


class RollbackRecord(BaseModel):
    snapshot_id: str
    triggered_by: str
    applied: bool
```

```python
# src/embedded_ai_toolchain/runtime/rollback_store.py
import json
from pathlib import Path


class RollbackStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, rollback_id: str, payload: dict) -> Path:
        path = self.root / f"{rollback_id}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
```

- [ ] **Step 4: Extend executor repair-attempt handling**

```python
# src/embedded_ai_toolchain/orchestrator/executor.py
# when repair fails:
# - write a rollback metadata record bound to the latest workspace snapshot
# - mark repair_attempts[-1]["rolled_back"] = True
```

- [ ] **Step 5: Re-run the rollback semantics test**

Run:

```powershell
python -m pytest F:\AI-tool\tests\test_rollback_semantics.py -v
```

Expected:

```text
PASSED
```

- [ ] **Step 6: Commit**

```powershell
git add F:\AI-tool\src\embedded_ai_toolchain\contracts\rollback.py F:\AI-tool\src\embedded_ai_toolchain\runtime\rollback_store.py F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py F:\AI-tool\src\embedded_ai_toolchain\runtime\run_record.py F:\AI-tool\tests\test_rollback_semantics.py
git commit -m "feat: add rollback-aware repair metadata"
```

## Spec Coverage Review

- Covered: runtime author/review/build/flash/verify/diagnosis/repair identity chain from sections 7 and 14.
- Covered: Oracle Definition governance and baseline reconfirmation from sections 12.4, 15.5, and 18.
- Covered: recovery action integration into executor exits from sections 12.5 and 17.
- Covered: support-matrix data exposure from sections 9, 16, and 18.
- Covered: rollback-aware repair semantics from sections 12.3, 13.4, and 14.

Known remaining gap after this plan:
- This phase still does not create a truly concurrent distributed scheduler across independent processes or remote workers. The circular supervision model remains represented inside one orchestrator kernel with explicit runtime identities and artifacts rather than as a networked multi-agent control plane.
