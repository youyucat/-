# Feature Intake Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a feature-level intake gate between project inspection and contract creation so embedded feature requests cannot proceed without required hardware and acceptance facts.

**Architecture:** Keep project normalization in the existing bootstrap plus intake path. Add a separate feature-intake request/response model, a service that derives blocking unknowns by feature type, a public tool entrypoint for agents, a dedicated `.embedded_ai/context/feature-current.json` artifact, and CLI gating in `contract` and `run`.

**Tech Stack:** Python, Pydantic, Typer, pytest

---

### Task 1: Add Feature Intake Service Tests

**Files:**
- Create: `F:\AI-tool\tests\test_feature_intake.py`
- Modify: `F:\AI-tool\tests\test_cli_product_commands.py`

- [ ] **Step 1: Write the failing service tests**

Add tests for:
- `display_game` requests block when OLED/controller/bus/resolution/pins/jump input/acceptance are missing
- `display_game` requests proceed when those facts are present
- CLI `contract` blocks when feature intake was not completed
- CLI `feature-intake` writes `feature-current.json`

- [ ] **Step 2: Run tests to verify they fail**

Run:
`python -m pytest F:\AI-tool\tests\test_feature_intake.py F:\AI-tool\tests\test_cli_product_commands.py -q`

Expected:
`FAIL because feature intake models, service, CLI command, and gating do not exist yet`

### Task 2: Add Public Feature Intake Contracts And API

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\contracts\feature_intake.py`
- Create: `F:\AI-tool\src\embedded_ai_toolchain\agent_api\feature_intake_api.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\tool_entrypoints.py`

- [ ] **Step 1: Implement request and response models**

Requirements:
- request carries `feature_goal`, `feature_type`, `acceptance_mode`, and declared hardware facts
- response carries `can_proceed`, `blocking_unknown_keys`, `next_action`, `unknowns`, and normalized `confirmed_facts`

- [ ] **Step 2: Expose a public callable entrypoint**

Requirements:
- add `run_feature_intake_tool`
- keep output JSON-safe for Claude/Codex callers

### Task 3: Implement Feature Intake Evaluation And Artifact Persistence

**Files:**
- Create: `F:\AI-tool\src\embedded_ai_toolchain\intake\feature_service.py`
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\runtime\governance_workspace.py`

- [ ] **Step 1: Implement minimal requirement profiles**

Requirements:
- `display_game` requires:
  - `display_controller`
  - `display_bus`
  - `display_resolution`
  - `display_pins`
  - `jump_input`
  - `acceptance_mode`
- generate `UnknownItem` records with blocking severity and explicit questions

- [ ] **Step 2: Persist feature intake artifacts**

Requirements:
- write `.embedded_ai/context/feature-current.json`
- keep project-level `current.json` untouched
- allow CLI to read the feature artifact for later gate checks

### Task 4: Add CLI `feature-intake` And Contract Gate

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\cli.py`
- Modify: `F:\AI-tool\README.md`

- [ ] **Step 1: Add `feature-intake` command**

Requirements:
- input from `--file`
- invoke the public feature intake entrypoint
- write `feature-current.json`
- record a workflow snapshot with stage `feature-intake`

- [ ] **Step 2: Gate `contract` and `run` on feature intake**

Requirements:
- if `feature-current.json` is missing, block with structured output
- if `feature-current.json` has `can_proceed=false`, block with `resolve_unknowns`
- preserve mock smoke testing by allowing a completed minimal feature intake request

### Task 5: Verify Focused And Full Suites

**Files:**
- Test: `F:\AI-tool\tests\test_feature_intake.py`
- Test: `F:\AI-tool\tests\test_cli_product_commands.py`
- Test: `F:\AI-tool\tests\test_tool_entrypoints.py`

- [ ] **Step 1: Run focused verification**

Run:
`python -m pytest F:\AI-tool\tests\test_feature_intake.py F:\AI-tool\tests\test_cli_product_commands.py F:\AI-tool\tests\test_tool_entrypoints.py -q`

Expected:
`all pass`

- [ ] **Step 2: Run full repository verification**

Run:
`python -m pytest -q`

Expected:
`all pass`
