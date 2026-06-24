# CLI Productization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the current placeholder CLI into a real Claude/Codex-callable product entrypoint for existing embedded projects and governed mock execution.

**Architecture:** Keep the callable kernel and skills unchanged as the stable core. Add a thin CLI product layer that creates governance artifacts, inspects existing projects, persists change contracts, and drives either mock loop execution or real-project planning through existing public APIs.

**Tech Stack:** Python, Typer, Pydantic, pytest

---

### Task 1: Add CLI Product Command Tests

**Files:**
- Create: `F:\AI-tool\tests\test_cli_product_commands.py`

- [ ] **Step 1: Write the failing tests**

Add tests for:
- `init` creates `.embedded_ai/`, `AGENTS.md`, and `CLAUDE.md`
- `inspect` classifies a CubeMX + Keil project and persists `.embedded_ai/context/current.json`
- `contract` persists a JSON contract into `.embedded_ai/contracts/`
- `run` executes the mock loop and mirrors a governed report
- `doctor` reports structured readiness for a detected project

- [ ] **Step 2: Run the CLI test file and verify it fails**

Run:
`python -m pytest F:\AI-tool\tests\test_cli_product_commands.py -q`

Expected:
`FAIL because the CLI commands do not exist yet`

### Task 2: Implement CLI Commands Against Existing Public APIs

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\cli.py`
- Modify: `F:\AI-tool\pyproject.toml`

- [ ] **Step 1: Implement `init`**

Requirements:
- create the governance workspace using `GovernanceWorkspace`
- create root bridge files
- emit JSON-safe output with created paths

- [ ] **Step 2: Implement `inspect`**

Requirements:
- call bootstrap/intake public APIs
- persist normalized facts to `.embedded_ai/context/current.json`
- persist a workflow snapshot to `.embedded_ai/workflow/current.json`
- emit JSON-safe inspection output

- [ ] **Step 3: Implement `contract`**

Requirements:
- read a contract JSON file
- route it through `run_change_contract_tool`
- persist into `.embedded_ai/contracts/`
- emit artifact path

- [ ] **Step 4: Implement `run`**

Requirements:
- support governed mock execution now
- support real-project auto-planning via bootstrap + variant planning when `adapter_mode=real`
- load an optional change contract artifact
- emit JSON-safe run output and ensure `.embedded_ai/reports/` contains the mirrored run artifact

- [ ] **Step 5: Implement `doctor` and console entry**

Requirements:
- detect common local tooling through `shutil.which`
- report a structured project readiness summary when `project_root` is provided
- add a console script entrypoint for `embedded-ai`

### Task 3: Update Product Docs

**Files:**
- Modify: `F:\AI-tool\README.md`

- [ ] **Step 1: Replace placeholder CLI usage with product CLI usage**

Requirements:
- document `embedded-ai init`
- document `embedded-ai inspect`
- document `embedded-ai contract`
- document `embedded-ai run`
- document `embedded-ai doctor`
- state clearly that CLI is the main V1 entrypoint and skills are the governance layer

### Task 4: Verify CLI Product Surface

**Files:**
- Test: `F:\AI-tool\tests\test_cli_product_commands.py`
- Test: `F:\AI-tool\tests\test_tool_entrypoints.py`

- [ ] **Step 1: Run focused CLI and entrypoint verification**

Run:
`python -m pytest F:\AI-tool\tests\test_cli_product_commands.py F:\AI-tool\tests\test_tool_entrypoints.py -q`

Expected:
`all pass`

- [ ] **Step 2: Run full repository verification**

Run:
`python -m pytest -q`

Expected:
`all pass`
