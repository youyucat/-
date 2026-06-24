# Interactive Feature Intake Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade feature intake from passive blocking output into an interactive question-and-answer flow that actively resolves missing embedded feature facts.

**Architecture:** Reuse the existing feature-intake evaluator and keep it as the source of truth for missing fields. Add an interactive CLI layer that loops over blocking unknowns, prompts for the missing fact, updates the request payload, re-runs evaluation, and persists the resulting feature context artifact.

**Tech Stack:** Python, Typer, pytest

---

### Task 1: Add Failing Interactive CLI Tests

**Files:**
- Modify: `F:\AI-tool\tests\test_cli_product_commands.py`

- [ ] **Step 1: Write the failing tests**

Add tests for:
- `feature-intake --interactive` asks follow-up questions for an incomplete `display_game` request and finishes with `can_proceed=true`
- `run` remains blocked if `feature-current.json` is still blocked

- [ ] **Step 2: Run tests to verify they fail**

Run:
`python -m pytest F:\AI-tool\tests\test_cli_product_commands.py -q`

Expected:
`FAIL because interactive prompting does not exist yet`

### Task 2: Implement Interactive Follow-Up Resolution

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\cli.py`

- [ ] **Step 1: Add interactive prompt loop**

Requirements:
- support `embedded-ai feature-intake --interactive --file ...`
- prompt sequentially for each missing fact
- update the feature request payload in memory
- re-run feature intake until `can_proceed=true` or no blocking facts remain unresolved

- [ ] **Step 2: Handle structured pin and input answers**

Requirements:
- for I2C display bus, prompt `SCL` and `SDA`
- for SPI display bus, prompt `SCK`, `MOSI`, `CS`, `DC`, and `RES`
- for jump input, prompt a single pin and store it under `input_keys.jump`

### Task 3: Keep Persistence And Gates Correct

**Files:**
- Modify: `F:\AI-tool\src\embedded_ai_toolchain\cli.py`
- Modify: `F:\AI-tool\README.md`

- [ ] **Step 1: Persist resolved feature context**

Requirements:
- `feature-current.json` must contain the final evaluated result
- workflow snapshots must still be written

- [ ] **Step 2: Document interactive usage**

Requirements:
- README must show `embedded-ai feature-intake --interactive`
- explain that contract/run stay blocked until feature intake passes

### Task 4: Verify Focused And Full Suites

**Files:**
- Test: `F:\AI-tool\tests\test_cli_product_commands.py`
- Test: `F:\AI-tool\tests\test_feature_intake.py`

- [ ] **Step 1: Run focused verification**

Run:
`python -m pytest F:\AI-tool\tests\test_cli_product_commands.py F:\AI-tool\tests\test_feature_intake.py -q`

Expected:
`all pass`

- [ ] **Step 2: Run full repository verification**

Run:
`python -m pytest -q`

Expected:
`all pass`
