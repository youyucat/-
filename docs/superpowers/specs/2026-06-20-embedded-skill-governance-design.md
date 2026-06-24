# Embedded Skill Governance Design

Date: 2026-06-20

## Goal

Define the V1 skill-layer design for the embedded AI toolchain so Claude Code, Codex, and similar coding agents can generate code under strict embedded governance without moving code generation into the kernel itself.

This design keeps the current callable kernel focused on:

- project detection
- Phase 0 intake
- governed execution planning
- review/build/flash/verify/diagnose/repair loop execution
- run-record capture

This design adds a skill-governed code generation layer above the kernel.

## Problem Statement

The current V1 kernel already provides:

- bootstrap and acceptance-variant planning
- intake and unknown resolution gates
- governed execution planning
- execution loop control
- diagnosis, repair, recovery, and run records

What it does not yet provide is a rigorous way to govern feature implementation work when the user asks for a functional embedded requirement such as:

- show `WELCOME` on LCD
- add UART command handling
- create a FreeRTOS task set
- implement sensor read and report flow

The missing capability is not "a built-in model that writes code". The correct V1 direction is:

- external coding agents such as Claude Code or Codex generate code
- the embedded AI toolchain governs how that generation is requested, scoped, reviewed, verified, and accepted

## Non-Goals

This V1 design does not:

- implement a new in-kernel LLM code generator
- allow free-text feature requests to directly modify code
- allow unrestricted repository-wide code changes
- replace Phase 0 intake or execution planning
- claim generic automated LCD/framebuffer runtime capture for every board

## Design Principle

The embedded toolchain must govern the coding agent instead of impersonating the coding agent.

That means the toolchain is responsible for:

- requirement clarification
- change scoping
- architectural and coding-rule enforcement
- execution gating
- acceptance binding
- diagnosis and repair boundaries

The coding agent is responsible for:

- producing code changes inside the allowed scope
- following the provided skill constraints
- stopping when the contract, review gate, or execution gate blocks progress

## Layered Architecture

The full V1 architecture is split into two layers.

### 1. Skill Governance Layer

This is the new layer added by this design.

It governs:

- what the user actually wants implemented
- what files may be touched
- what architecture and coding rules apply
- what acceptance target must be satisfied for each batch
- whether the coding agent may proceed to edit files

It is implemented as a skill set for Claude/Codex style agents.

### 2. Callable Kernel Layer

This is the existing layer already present in the repository.

It governs:

- bootstrap
- intake
- loop planning
- review/build/flash/verify
- diagnose/repair/recovery
- run-record output

The kernel does not invent feature code. It executes and judges governed work.

## Core Decision

V1 will use skills to constrain code generation rather than building code generation directly into the kernel.

This means:

- the model still writes the code
- the toolchain decides whether the model is allowed to write
- the toolchain constrains where and how the model writes
- the toolchain validates whether the written code is structurally and functionally acceptable

## Skill Set

V1 should introduce five new governance skills.

### `embedded-requirement-intake`

Purpose:

- convert a user feature request into explicit engineering facts before any code changes

Responsibilities:

- confirm feature goal
- confirm target board/chip/project root
- confirm BSP vs RTOS scenario
- confirm peripherals and pin mappings involved in the feature
- confirm performance or footprint constraints
- confirm acceptance mode
- confirm explicit unknowns

Hard rule:

- if blocking engineering facts remain unknown, no code generation may begin

### `embedded-change-contract`

Purpose:

- convert a clarified feature request into a strict JSON change contract

This is the key pre-generation artifact for V1.

The contract must be machine-checkable and must exist before any file editing.

Minimum contract fields:

- `batch_id`
- `goal`
- `batch_goal`
- `allowed_files`
- `change_intent_by_file`
- `acceptance_target`
- `constraints`
- `risk_level`
- `stop_conditions`

Required properties:

- `allowed_files` is a whitelist
- `change_intent_by_file` explains the reason for every file touch
- `acceptance_target` is mandatory for every batch
- the contract is specific to a single bounded batch, not an entire large feature rollout

### `embedded-coding-standards`

Purpose:

- constrain how the coding agent writes and structures code

This skill is the embedded coding constitution for generated changes.

It should absorb and adapt embedded-focused standards such as:

- layer boundaries
- dependency direction
- BSP/HAL/vendor isolation
- ISR and concurrency discipline
- state ownership rules
- memory allocation policy
- error handling policy
- naming and file organization rules
- comment discipline

This skill must also govern change boundaries, not only style.

It must state:

- which layers may be modified for the current batch
- which directories are forbidden
- what kinds of cross-layer shortcuts are prohibited

### `embedded-review-gate`

Purpose:

- review each generated batch before execution

Responsibilities:

- verify only whitelisted files changed
- verify file changes match the contract intent
- verify architecture rules were not violated
- verify no forbidden patterns were introduced
- verify the batch still maps to the declared acceptance target

Hard rule:

- a failed review gate blocks the batch before build/flash/verify

### `embedded-acceptance-binding`

Purpose:

- force every batch to declare how functional success will be judged

Accepted V1 binding types may include:

- serial pattern
- serial request/response
- TCP message pattern
- governed LCD oracle contract shape
- manual checkpoint

Hard rule:

- no batch may proceed without an acceptance target

This prevents "code looks correct" from being treated as success.

## Change Contract Format

The V1 pre-generation contract should be JSON-first.

Example shape:

```json
{
  "batch_id": "uart-status-001",
  "goal": "Add a UART status command that reports system health",
  "batch_goal": "Implement parser entry and response formatting only",
  "allowed_files": [
    "App/uart_cmd.c",
    "App/uart_cmd.h",
    "App/status_service.c",
    "App/status_service.h"
  ],
  "change_intent_by_file": {
    "App/uart_cmd.c": "Add command parser branch for STATUS",
    "App/uart_cmd.h": "Expose STATUS command entry",
    "App/status_service.c": "Provide status string builder",
    "App/status_service.h": "Expose status query interface"
  },
  "acceptance_target": {
    "type": "serial_pattern",
    "expect": "STATUS:OK"
  },
  "constraints": [
    "Do not modify vendor HAL",
    "Do not add dynamic allocation",
    "Do not modify interrupt handlers in this batch"
  ],
  "risk_level": "medium",
  "stop_conditions": [
    "If command path requires UART driver refactor, stop and produce a new contract",
    "If additional files are needed, stop and request contract expansion"
  ]
}
```

## Batch-Oriented Execution

V1 should execute feature implementation in batches instead of a single unrestricted edit wave.

This was chosen because the user explicitly preferred:

- file whitelist governance
- batched execution
- acceptance binding per batch

Benefits:

- easier review
- easier rollback
- easier diagnosis
- smaller failure surface
- clearer mapping between change and verification result

Batch rule:

- each batch must complete its own contract, review gate, and acceptance binding before the next batch begins

## Main Workflow

The intended V1 workflow becomes:

1. `embedded-requirement-intake`
2. existing bootstrap/intake tooling as needed
3. `embedded-change-contract`
4. `embedded-coding-standards`
5. coding agent edits files only inside the batch contract
6. `embedded-review-gate`
7. existing callable kernel loop:
   - review
   - build
   - flash
   - verify
   - diagnose
   - repair
   - review
8. if the batch passes, move to the next batch
9. if the batch fails structurally, regenerate the contract or stop
10. if the batch fails functionally, use diagnosis/repair rules without silently expanding scope

## Interaction with Existing Kernel

The new skill governance layer must not conflict with the current callable kernel.

Mapping:

- skill layer decides whether code generation may begin
- `run_bootstrap_tool` and `run_bootstrap_and_intake_tool` still govern project normalization
- `run_bootstrap_and_intake_and_plan_tool` and `plan_variant_execution_tool` still govern loop planning
- `run_loop_tool` still governs execution
- `run_diagnosis_tool` and `run_repair_tool` still govern structured failure handling

Constraint:

- the kernel must treat generated code as untrusted until review/build/verify pass

## Safety and Governance Rules

V1 must enforce the following rules.

### Rule 1: No generation without clarified requirements

If chip, pins, interface path, execution scenario, or acceptance path is unclear, the skill layer must stop.

### Rule 2: No code edits without a JSON change contract

Free-text "go implement this" is not sufficient.

### Rule 3: No out-of-contract file changes

If the coding agent needs more files, it must stop and request contract expansion.

### Rule 4: No batch without an acceptance target

Every code batch must be tied to how it will be judged.

### Rule 5: No silent scope expansion during diagnosis or repair

Diagnosis and repair may propose follow-up work, but they must not retroactively authorize unrelated changes.

### Rule 6: No architecture override by convenience

Generated code must follow the embedded coding standards even if the model believes a shortcut is faster.

## Run Record Expectations

The callable kernel already records generation/review/governor outputs, but those are currently generic.

After this design enters implementation, the run record target for this governance layer is to capture:

- requirement session reference
- batch contract identifier
- allowed files for the batch
- acceptance target for the batch
- review gate result for the batch
- execution result linked to the batch

This is not required in this design document as an already-finished implementation detail, but it is required as the intended V1 governance direction.

## Public Surface Implication

The current public surface is callable entrypoints plus plugin skills.

This design adds new skill-facing governance artifacts while preserving the current low-level execution API surface in V1.

Near-term public shape:

- keep existing callable kernel entrypoints
- add new governance skills in the plugin layer
- use those skills to structure how Claude/Codex invokes the existing entrypoints

That preserves compatibility while upgrading the actual user experience from "loop-only" to "governed implementation plus loop".

## Project Governance Workspace

V1 also needs a stable project-side workspace convention so the same governed flow can be attached to real user projects without scattering governance artifacts across source directories.

The recommended workspace root is:

- `.embedded_ai/`

Recommended subdirectories:

- `.embedded_ai/context/`
- `.embedded_ai/workflow/`
- `.embedded_ai/contracts/`
- `.embedded_ai/reports/`
- `.embedded_ai/variants/`

Purpose of each directory:

- `.embedded_ai/context/`
  - normalized project facts
  - confirmed chip and board identity
  - scenario classification
  - accepted pin mappings
  - support-boundary annotations

- `.embedded_ai/workflow/`
  - build, flash, verify configuration snapshots
  - chosen backend configuration
  - runner policy inputs
  - execution approval mode

- `.embedded_ai/contracts/`
  - JSON change contracts
  - verification contracts
  - governed LCD oracle contract shapes
  - future review-gate artifacts

- `.embedded_ai/reports/`
  - generated run reports
  - diagnosis summaries
  - review outputs
  - acceptance summaries

- `.embedded_ai/variants/`
  - managed acceptance variants already supported by the current bootstrap flow

Hard rules:

- governance artifacts must not be mixed into vendor source directories
- project facts must be stored as explicit artifacts, not reconstructed ad hoc each run
- contracts used by the execution loop must have a stable on-disk home

This workspace convention complements the callable kernel and keeps future upgrades compatible with enterprise and distributed variants.

## Adapter Contract Layer

V1 should also define a formal adapter contract layer above backend-specific implementations.

Purpose:

- let multiple chip/toolchain ecosystems expose the same governed capabilities
- decouple plugin skills and planning logic from hard-coded backend details
- make future STM32CubeIDE, ESP-IDF, WCH, and RISC-V support incremental instead of architectural

The adapter contract layer should describe a backend in terms of governed capabilities rather than individual scripts.

Minimum V1 adapter contract responsibilities:

- `doctor`
  - report environment and backend readiness

- `inspect`
  - classify a project and extract normalized facts

- `plan`
  - emit build, flash, and verify command plans

- `build`
  - compile through the approved backend

- `flash`
  - program the target through the approved backend

- `verify`
  - execute the declared acceptance path

- `dry_run`
  - preview every above action without side effects

Hard rules:

- every adapter must support dry-run semantics
- adapters must not hard-code personal machine paths as required defaults
- adapters must expose capability gaps explicitly instead of silently degrading

V1 relationship to current code:

- existing `adapters/real/` implementations remain the execution substrate
- the new adapter contract layer becomes the normalization target for future planner and skill logic
- this layer does not replace the current real adapters in the same phase; it formalizes their common shape

## Skill Recommendation and Installation Boundary

V1 should not assume every project needs every skill.

The recommended behavior is:

- inspect the project first
- recommend a minimal skill set for the detected scenario
- allow the user to choose whether to install only recommended skills or a broader set

Hard rule:

- do not default to full skill installation for every project

This reduces rule collisions and keeps the governance layer scenario-aware rather than globally overfitted.

## Why This Design Is Correct For V1

This design matches the user priorities:

- rigorous
- correct
- usable
- iterative

It avoids the wrong direction of embedding a free-form generator into the kernel.

It also preserves future upgrade paths:

- enterprise collaboration can add approval roles around the same contracts
- distributed multi-agent execution can schedule batches using the same contract format
- future RISC-V and broader chip support can reuse the same governance shape
- stronger static analyzers can be added under review gate without redesigning the full platform

## Open Implementation Scope

The following items are in scope for the next implementation phase:

- create the new governance skills
- define the JSON change contract schema in code
- add tests for contract-required generation flow
- connect generation governance outputs to run records
- ensure plugin documentation clearly separates governance skills from execution skills
- define the `.embedded_ai/` governance workspace convention in code-facing docs
- introduce the adapter contract abstraction as a V1 extension seam

The following items are explicitly deferred:

- generic universal LCD runtime automation
- automatic installer/environment bootstrap
- enterprise multi-user approvals
- distributed agent scheduling

## Final V1 Position

The embedded AI toolchain V1 should be described as:

"A Claude/Codex-callable embedded governance and execution kernel that constrains code generation through skills and validates implementation through a governed embedded acceptance loop."

That statement is accurate, bounded, and compatible with future growth.
