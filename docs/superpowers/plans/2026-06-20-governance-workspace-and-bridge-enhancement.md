# Governance Workspace And Bridge Enhancement Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add bridge-file generation, richer `.embedded_ai/context` and `.embedded_ai/workflow` artifact flows, and upgraded layered schemas for change contracts and review artifacts.

**Architecture:** Extend the existing governance workspace instead of replacing it. Keep current public entrypoints stable while adding richer artifacts and root-level bridge files that point back to `.embedded_ai/`.

**Tech Stack:** Python, Pydantic, pytest, Markdown artifacts

---

### Task 1: Add Bridge File Generation

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\governance_workspace.py`
- Test: `F:\AI-tool\tests\test_governance_workspace.py`

- [ ] **Step 1: Write the failing test**

```python
def test_governance_workspace_generates_root_bridge_files(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    agents_path, claude_path = workspace.write_bridge_files()

    assert agents_path == tmp_path / "AGENTS.md"
    assert claude_path == tmp_path / "CLAUDE.md"
    assert ".embedded_ai/context/" in agents_path.read_text(encoding="utf-8")
    assert ".embedded_ai/workflow/" in claude_path.read_text(encoding="utf-8")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k bridge_files -q`
Expected: FAIL because `write_bridge_files()` does not exist

- [ ] **Step 3: Write minimal implementation**

Implementation requirements:
- generate `AGENTS.md` in project root
- generate `CLAUDE.md` in project root
- each file must point back to `.embedded_ai/context/`, `.embedded_ai/workflow/`, `.embedded_ai/contracts/`, and `.embedded_ai/reports/`
- keep file content minimal and command-style

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k bridge_files -q`
Expected: PASS

### Task 2: Add Context Artifact Flow

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\governance_context.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\governance_workspace.py`
- Test: `F:\AI-tool\tests\test_governance_workspace.py`

- [ ] **Step 1: Write the failing test**

```python
def test_governance_workspace_persists_context_with_confirmed_unknowns_and_last_question(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    path = workspace.write_context(
        {
            "schema_version": "1",
            "confirmed_facts": {"chip_name": "STM32F411RET6"},
            "unknowns": [{"key": "lcd_reset_pin", "severity": "blocking"}],
            "last_question": "Confirm LCD reset pin",
        }
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["confirmed_facts"]["chip_name"] == "STM32F411RET6"
    assert payload["unknowns"][0]["key"] == "lcd_reset_pin"
    assert payload["last_question"] == "Confirm LCD reset pin"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k persists_context -q`
Expected: FAIL because `write_context()` does not exist

- [ ] **Step 3: Write minimal implementation**

Implementation requirements:
- persist current context under `.embedded_ai/context/current.json`
- preserve:
  - confirmed facts
  - unknowns
  - last question
  - updated timestamp

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k persists_context -q`
Expected: PASS

### Task 3: Add Workflow Snapshot And History Flow

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\workflow_snapshot.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\governance_workspace.py`
- Test: `F:\AI-tool\tests\test_governance_workspace.py`

- [ ] **Step 1: Write the failing test**

```python
def test_governance_workspace_persists_workflow_current_and_history(tmp_path: Path) -> None:
    workspace = GovernanceWorkspace(tmp_path)

    current_path, history_path = workspace.write_workflow_snapshot(
        "snapshot-001",
        {
            "schema_version": "1",
            "build_backend": "keil-mdk",
            "flash_backend": "jlink",
            "verification_mode": "serial",
        },
    )

    assert current_path == tmp_path / ".embedded_ai" / "workflow" / "current.json"
    assert history_path == tmp_path / ".embedded_ai" / "workflow" / "history" / "snapshot-001.json"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k workflow_current_and_history -q`
Expected: FAIL because `write_workflow_snapshot()` does not exist

- [ ] **Step 3: Write minimal implementation**

Implementation requirements:
- persist current workflow snapshot to `.embedded_ai/workflow/current.json`
- persist historical snapshot to `.embedded_ai/workflow/history/<snapshot-id>.json`
- create history directory automatically

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_governance_workspace.py -k workflow_current_and_history -q`
Expected: PASS

### Task 4: Upgrade Change Contract Schema

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\change_contract.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\change_contract_api.py`
- Test: `F:\AI-tool\tests\test_change_contract.py`

- [ ] **Step 1: Write the failing test**

```python
def test_change_contract_supports_layered_meta_inputs_outputs_shape() -> None:
    contract = ChangeContract(
        schema_version="1",
        batch_id="uart-status-001",
        meta={"author": "codex", "mode": "feature_batch"},
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c"],
        change_intent_by_file={"App/uart_cmd.c": "Add STATUS command parser branch"},
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
        inputs={"scenario": "freertos"},
        outputs={"expected_artifacts": ["review artifact", "run record"]},
    )

    assert contract.meta["author"] == "codex"
    assert contract.inputs["scenario"] == "freertos"
    assert contract.outputs["expected_artifacts"] == ["review artifact", "run record"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_change_contract.py -k layered_meta_inputs_outputs_shape -q`
Expected: FAIL because the model lacks those fields

- [ ] **Step 3: Write minimal implementation**

Implementation requirements:
- keep current fields backward-compatible
- add:
  - `schema_version`
  - `meta`
  - `inputs`
  - `outputs`

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_change_contract.py -k layered_meta_inputs_outputs_shape -q`
Expected: PASS

### Task 5: Upgrade Review Artifact Schema

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\contracts\review.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\orchestrator\executor.py`
- Test: `F:\AI-tool\tests\test_review_artifacts.py`

- [ ] **Step 1: Write the failing test**

```python
def test_review_artifact_contains_layered_inputs_checks_and_decisions(tmp_path: Path) -> None:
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

    review_artifact = next((tmp_path / ".embedded_ai" / "contracts").glob("review-*.json"))
    payload = json.loads(review_artifact.read_text(encoding="utf-8"))
    assert "inputs" in payload
    assert "checks" in payload
    assert "decisions" in payload
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest F:\AI-tool\tests\test_review_artifacts.py -k layered_inputs_checks_and_decisions -q`
Expected: FAIL because artifact payload is still flat

- [ ] **Step 3: Write minimal implementation**

Implementation requirements:
- review artifact JSON must include:
  - `inputs`
  - `checks`
  - `decisions`
  - `outputs`
- keep existing `review` and `governor` fields until callers can migrate

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest F:\AI-tool\tests\test_review_artifacts.py -k layered_inputs_checks_and_decisions -q`
Expected: PASS

### Task 6: Run Focused And Full Verification

**Files:**
- Test: `F:\AI-tool\tests\test_governance_workspace.py`
- Test: `F:\AI-tool\tests\test_change_contract.py`
- Test: `F:\AI-tool\tests\test_change_contract_api.py`
- Test: `F:\AI-tool\tests\test_review_artifacts.py`
- Test: `F:\AI-tool\tests\test_plugin_skills.py`

- [ ] **Step 1: Run focused enhancement suite**

Run:
`python -m pytest F:\AI-tool\tests\test_governance_workspace.py F:\AI-tool\tests\test_change_contract.py F:\AI-tool\tests\test_change_contract_api.py F:\AI-tool\tests\test_review_artifacts.py F:\AI-tool\tests\test_plugin_skills.py -q`

Expected: all pass

- [ ] **Step 2: Run full suite**

Run:
`python -m pytest -q`

Expected: all pass
