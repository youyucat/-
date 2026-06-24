# Embedded Skill Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the first real V1 skill-governed code-generation controls by introducing a JSON change contract, wiring generation records to that contract shape, and exposing governance skills in the plugin layer.

**Architecture:** Keep the callable execution kernel intact and add a thin governance layer around it. The first implementation pass introduces typed change-contract artifacts, upgrades generation records from generic placeholders to governed metadata containers, and adds plugin skills that explicitly structure how Claude/Codex must prepare, constrain, and review code generation before invoking the loop.

**Tech Stack:** Python, Pydantic, pytest, Markdown plugin skills

---

### Task 1: Add Change Contract Types

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\change_contract.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\__init__.py`
- Test: `F:\AI-tool\tests\test_change_contract.py`

- [ ] **Step 1: Write the failing test**

```python
from embedded_ai_toolchain.contracts.change_contract import AcceptanceTarget, ChangeContract


def test_change_contract_model_captures_batch_scope_and_acceptance_target() -> None:
    contract = ChangeContract(
        batch_id="uart-status-001",
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        change_intent_by_file={
            "App/uart_cmd.c": "Add STATUS command parser branch",
            "App/uart_cmd.h": "Expose STATUS command entry",
        },
        acceptance_target=AcceptanceTarget(type="serial_pattern", expect="STATUS:OK"),
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
    )

    assert contract.batch_id == "uart-status-001"
    assert contract.acceptance_target.type == "serial_pattern"
    assert contract.allowed_files == ["App/uart_cmd.c", "App/uart_cmd.h"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_change_contract.py -q`
Expected: FAIL with import or model-not-found error for `change_contract`

- [ ] **Step 3: Write minimal implementation**

```python
from pydantic import BaseModel, Field


class AcceptanceTarget(BaseModel):
    type: str
    expect: str | None = None
    request: str | None = None
    host: str | None = None
    port: int | None = None
    oracle_name: str | None = None


class ChangeContract(BaseModel):
    batch_id: str
    goal: str
    batch_goal: str
    allowed_files: list[str] = Field(default_factory=list)
    change_intent_by_file: dict[str, str] = Field(default_factory=dict)
    acceptance_target: AcceptanceTarget
    constraints: list[str] = Field(default_factory=list)
    risk_level: str
    stop_conditions: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_change_contract.py -q`
Expected: PASS

### Task 2: Upgrade GenerationRecord To Carry Governance Metadata

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\generation.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\generation\service.py`
- Test: `F:\AI-tool\tests\test_generation_review_outputs.py`

- [ ] **Step 1: Write the failing test**

```python
from embedded_ai_toolchain.generation.service import GenerationService


def test_generation_service_can_emit_governed_change_contract_metadata() -> None:
    generation = GenerationService().generate(
        feature_goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
    )

    assert generation.feature_goal == "Add UART status reporting"
    assert generation.batch_goal == "Implement parser branch"
    assert generation.allowed_files == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert generation.acceptance_target["type"] == "serial_pattern"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_generation_review_outputs.py -k governed_change_contract_metadata -q`
Expected: FAIL because `GenerationService.generate()` does not accept the new arguments or `GenerationRecord` lacks the fields

- [ ] **Step 3: Write minimal implementation**

```python
from pydantic import BaseModel, Field


class GenerationRecord(BaseModel):
    attempted: bool
    change_intent: str
    assumptions: list[str] = Field(default_factory=list)
    impact_scope: list[str] = Field(default_factory=list)
    dangerous_actions: list[str] = Field(default_factory=list)
    manual_approval_granted: bool = False
    requires_review: bool = True
    requires_governor_clearance: bool = True
    feature_goal: str | None = None
    batch_goal: str | None = None
    allowed_files: list[str] = Field(default_factory=list)
    acceptance_target: dict[str, object] | None = None
```

```python
class GenerationService:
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
    ) -> GenerationRecord:
        effective_impact_scope = impact_scope or ["review", "build", "flash", "verify", "diagnose", "repair"]
        return GenerationRecord(
            attempted=True,
            change_intent="governed embedded loop execution",
            assumptions=[
                "phase0 intake already resolved blocking unknowns",
                "loop execution remains bounded by policy and approval gates",
            ],
            impact_scope=effective_impact_scope,
            dangerous_actions=dangerous_actions or [],
            manual_approval_granted=manual_approval_granted,
            requires_review=True,
            requires_governor_clearance=True,
            feature_goal=feature_goal,
            batch_goal=batch_goal,
            allowed_files=allowed_files or [],
            acceptance_target=acceptance_target,
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_generation_review_outputs.py -k governed_change_contract_metadata -q`
Expected: PASS

### Task 3: Persist Governance Metadata In Run Records

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`
- Test: `F:\AI-tool\tests\test_executor_mocked_loop.py`

- [ ] **Step 1: Write the failing test**

```python
def test_run_record_can_capture_generation_allowed_files_and_acceptance_target(tmp_path: Path) -> None:
    bundle = SequencedMockAdapterBundle(verify_results=[True], baseline_ok=True)
    writer = CapturingRunRecordWriter(tmp_path)
    executor = LoopExecutor(bundle, run_record_writer=writer)
    executor.generation_service = GenerationService()

    result = executor.run()

    assert result.final_state == "terminate"
    assert writer.last_payload is not None
    assert "allowed_files" in writer.last_payload["generation"]
    assert "acceptance_target" in writer.last_payload["generation"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_executor_mocked_loop.py -k generation_allowed_files_and_acceptance_target -q`
Expected: FAIL because the run record generation payload does not yet include those fields under the tested scenario

- [ ] **Step 3: Write minimal implementation**

```python
generation_record_raw = self.generation_service.generate(
    feature_goal=None,
    batch_goal=None,
    allowed_files=[],
    acceptance_target=None,
)
```

Implementation note:
- keep the current default runtime behavior unchanged
- ensure the serialized generation payload always includes the new fields so downstream agents can rely on a stable schema

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_executor_mocked_loop.py -k generation_allowed_files_and_acceptance_target -q`
Expected: PASS

### Task 4: Add Governance Skills To Plugin Surface

**Files:**
- Create: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-requirement-intake\SKILL.md`
- Create: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-change-contract\SKILL.md`
- Create: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-coding-standards\SKILL.md`
- Create: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-review-gate\SKILL.md`
- Create: `F:\AI-tool\plugins\embedded-ai-toolchain\skills\embedded-acceptance-binding\SKILL.md`
- Modify: `F:\AI-tool\plugins\embedded-ai-toolchain\.codex-plugin\plugin.json`
- Test: `F:\AI-tool\tests\test_plugin_skills.py`

- [ ] **Step 1: Write the failing test**

```python
def test_plugin_manifest_declares_governance_skills() -> None:
    payload = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))

    assert "skills/embedded-requirement-intake" in payload["skills"]
    assert "skills/embedded-change-contract" in payload["skills"]
    assert "skills/embedded-coding-standards" in payload["skills"]
    assert "skills/embedded-review-gate" in payload["skills"]
    assert "skills/embedded-acceptance-binding" in payload["skills"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_plugin_skills.py -k governance_skills -q`
Expected: FAIL because the new skills are not declared yet

- [ ] **Step 3: Write minimal implementation**

Implementation content requirements:
- `embedded-requirement-intake` must stop generation when blocking embedded facts remain unknown
- `embedded-change-contract` must require a JSON batch contract before editing
- `embedded-coding-standards` must constrain architecture, file scope, and forbidden changes
- `embedded-review-gate` must block out-of-contract edits before loop execution
- `embedded-acceptance-binding` must require an acceptance target for every batch

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_plugin_skills.py -k governance_skills -q`
Expected: PASS

### Task 5: Run Focused And Full Verification

**Files:**
- Modify: `F:\AI-tool\README.md` if needed for public-surface wording only
- Test: `F:\AI-tool\tests\test_change_contract.py`
- Test: `F:\AI-tool\tests\test_generation_review_outputs.py`
- Test: `F:\AI-tool\tests\test_executor_mocked_loop.py`
- Test: `F:\AI-tool\tests\test_plugin_skills.py`

- [ ] **Step 1: Run focused governance test set**

Run:
`python -m pytest F:\AI-tool\tests\test_change_contract.py F:\AI-tool\tests\test_generation_review_outputs.py F:\AI-tool\tests\test_executor_mocked_loop.py F:\AI-tool\tests\test_plugin_skills.py -q`

Expected: all pass

- [ ] **Step 2: Run full suite**

Run:
`python -m pytest -q`

Expected: all pass

- [ ] **Step 3: Review public wording**

Check:
- `F:\AI-tool\README.md`
- `F:\AI-tool\plugins\embedded-ai-toolchain\skills\*.md`

Confirm:
- governance skills are described as constraints on external code generation
- callable kernel is described as execution/verification infrastructure
- no text claims the kernel itself is a free-form code generator

## Self-Review

Spec coverage:
- The plan covers the new governance layer entry point through plugin skills.
- The plan covers the JSON change contract requirement.
- The plan covers upgrading generic generation metadata into governed metadata.
- The plan covers run-record visibility for governance context.

Placeholder scan:
- No `TODO`, `TBD`, or deferred implementation instructions are left inside task steps.

Type consistency:
- `AcceptanceTarget` and `ChangeContract` are introduced before generation payloads refer to acceptance metadata.
- `feature_goal`, `batch_goal`, `allowed_files`, and `acceptance_target` are used consistently between service, record, and tests.
