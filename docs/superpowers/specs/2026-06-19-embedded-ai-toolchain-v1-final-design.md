# Embedded AI Toolchain V1 Final Design

## 1. Product Positioning

This V1 is not a temporary automation script bundle and not an enterprise-complete platform.
It is a **personal-developer deployable, Claude/Codex-callable, governance-first embedded platform kernel**
that is explicitly designed to evolve into:

- enterprise multi-user collaboration
- distributed multi-agent scheduling
- broader multi-vendor chip support
- future RISC-V support

without rewriting the V1 kernel.

V1 priorities are fixed:

- rigorous
- correct
- usable
- iterable

The target "90% of scenarios" means the dominant scenario family defined by this product:

- ARM Cortex-M
- STM32 focused
- BareMetal and FreeRTOS
- ARM GCC
- OpenOCD, ST-Link, J-Link
- serial runtime logging
- TCP host-side verification
- personal embedded developer workflow

V1 does not claim full support for all embedded domains.

## 2. Formal Support Boundary

### 2.1 Architecture

- formal support: ARM
- future-ready but not formal in V1: RISC-V

### 2.2 Chip Strategy

- platform architecture must support multi-vendor extension
- V1 formal focus: STM32 family
- non-STM32 ARM chips default to experimental or manual-only unless they pass formal acceptance

### 2.3 Development Scenarios

- formal support: BareMetal
- formal support: FreeRTOS
- future-ready but not formal in V1: generic RTOS, bootloader-heavy, middleware-heavy scenarios

### 2.4 Capability Tiers

V1 formal capability tiers:

- C1: low resource
- C2: medium resource
- C3: high resource

### 2.5 Formal Toolchain Chain

V1 formal execution chain:

- ARM GCC
- OpenOCD
- ST-Link
- J-Link
- serial capture
- TCP verification

### 2.6 Delivery Surface

V1 formal delivery surface:

- Claude/Codex callable toolchain
- CLI

No formal V1 GUI commitment exists.

### 2.7 Support Level Declaration

Every target/scenario combination must explicitly resolve to one of:

- formal support
- experimental support
- manual-only

The platform must never pretend unsupported combinations are formally closed-loop supported.

## 3. V1 Completion Standard

V1 is only complete when all conditions below hold inside the formal support boundary:

1. Claude/Codex stable callable entrypoints are operational.
2. Phase 0 blocks unresolved critical unknowns before generation or flashing.
3. The governed state machine executes without unauthorized transitions.
4. Review, governor, diagnosis, and repair are real control surfaces, not placeholders.
5. Auto-repair is always bounded by policy, scope, risk tier, and stop conditions.
6. Run records fully explain why the platform advanced, blocked, or terminated.
7. Formal/experimental/manual-only support boundaries match real behavior.
8. Formal acceptance tasks pass on real STM32 hardware.

## 4. Architecture

V1 is a **platform-kernel architecture with personal-edition deployment**.

Deployment form now:

- single-node
- personal developer
- Claude/Codex callable

Architectural form now:

- platform kernel
- artifact-driven workflow
- policy-governed execution
- adapter-based backend integration
- upgrade-safe boundaries

## 5. Core Layers

### 5.1 Tool Surface Layer

Responsibilities:

- expose stable Claude/Codex tool entrypoints
- expose CLI
- validate and normalize requests
- enforce legal call order

Stable public entrypoints:

- `run_intake_tool`
- `run_loop_tool`
- `run_oracle_tool`
- `run_diagnosis_tool`
- `run_repair_tool`

### 5.2 Core Orchestrator Layer

Responsibilities:

- own the main state machine
- own stage progression
- own approval gates
- own retry, timeout, recovery, and termination semantics
- ensure all transitions are orchestrator-controlled

This layer must not embed chip-specific or backend-specific behavior.

### 5.3 Policy and Governance Layer

Responsibilities:

- load rules
- evaluate effective rules
- decide allow / approval required / block
- enforce review and governor semantics
- ensure governance never relaxes safety

### 5.4 Profile and Capability Registry Layer

Responsibilities:

- describe architecture, chip, scenario, capability, governance, support boundary
- synthesize effective profile
- express multi-chip and multi-scenario differences without touching the core loop

### 5.5 Execution Adapter Layer

Responsibilities:

- implement concrete toolchain actions
- normalize results
- shield the core from backend differences

Formal adapters:

- ARM GCC adapter
- OpenOCD adapter
- ST-Link adapter
- J-Link adapter
- serial adapter
- TCP verification adapter

### 5.6 Artifact and Evidence Layer

Responsibilities:

- manage all core artifacts
- persist evidence
- support diagnosis, repair, baseline, snapshot, rollback, and audit trails

## 6. Phase 0 Hard Gate

Phase 0 is mandatory before the governed loop.

It contains four sub-stages:

1. Project Intake
2. Target Confirmation
3. Constraint Confirmation
4. Baseline Confirmation

All AI-unreliable facts must enter the Unknowns Register.

Unknown severities:

- blocking
- warning
- informational

Blocking unknowns must stop:

- generation
- flash
- auto-repair

Typical blocking unknowns:

- chip identity unclear
- pin map incomplete
- debug interface unclear
- serial parameters unclear
- TCP verification contract unclear
- flash path unclear

## 7. Cold Start Branch

If no trusted baseline exists, V1 must use a cold-start branch:

`intake -> target -> constraints -> initial project validation -> minimum runnable verification -> first baseline establishment -> normal loop`

Before the first trusted baseline exists:

- no high-risk auto-repair
- no Oracle relaxation
- no fake stability declaration

## 8. Main State Machine

Formal main loop:

`Phase0 -> Generation -> Review -> Build -> Flash -> Verify -> Branch`

Branches:

- verify success -> terminate
- verify failure -> diagnosis -> repair -> review -> build -> flash -> verify

Formal states:

- generation
- review
- build
- flash
- verify
- diagnosis
- repair
- terminate

## 9. State Machine Iron Laws

1. blocking unknowns prevent generation
2. failure must enter diagnosis before repair
3. repair must re-enter review before build
4. no state may self-advance without orchestrator approval
5. every transition must be recorded

## 10. Generation Design

Generation must produce:

- change intent
- assumptions
- impact scope
- requires review
- requires governor clearance

Generation must not:

- bypass Phase 0
- expand beyond authorized scope
- silently modify Oracle
- override governance

## 11. Review Design

Review is the first authoritative governance gate.

It must emit:

- passed
- risk level
- must-fix findings
- rule hits

It must block at least:

- forbidden region modifications
- unauthorized dangerous actions
- unapproved Oracle-sensitive changes
- unapproved startup / interrupt / linker high-risk modifications
- uncontrolled cross-module drift

## 12. Governor Design

Governor watches for "lower layer overreach."

It must detect and record:

- self approval
- out-of-order execution
- hidden or insufficient evidence
- unauthorized dangerous action advancement
- repair drift beyond budget/scope

It must emit:

- passed
- violations
- blocking reason
- self approval detected
- evidence hidden
- out-of-order transition

## 13. Verify Design

Verify is the only success authority.

It must bind:

- raw serial evidence
- TCP verification evidence
- Oracle Definition version
- verification script version
- time windows and thresholds

The platform must never fake success by silently weakening Oracle criteria.

## 14. Diagnosis Design

Diagnosis must always precede repair.

Diagnosis output layers:

1. pipeline stage
2. technical category
3. repair recommendation

Diagnosis must distinguish:

- code problem
- project/configuration problem
- verification script problem
- environment/hardware problem

Diagnosis must aggregate evidence from:

- diff
- review
- build logs
- resource usage
- OpenOCD/ST-Link/J-Link logs
- serial logs
- TCP result
- history
- effective profile
- manifests

## 15. Repair Design

Repair must be diagnosis-driven and policy-bounded.

Repair output must include:

- summary
- applied scope
- patch plan
- stop reason
- next action

Patch plan must include:

- allowed scope
- intended change
- risk level

Risk tiers:

- L1 low
- L2 medium
- L3 high
- L4 auto-repair forbidden

Auto-repair stop conditions must include:

- repeated same-root-cause failure over threshold
- widening drift without verification improvement
- unresolved chip/interface identity
- insufficient evidence
- boot/security/Oracle/core-startup high-risk zones

## 16. Rule System

Rule priority is fixed:

1. Safety / Hard Stop
2. Platform Global
3. Architecture
4. Scenario
5. Chip Capability
6. Governance
7. Project

Governance may control workflow progression but may never relax safety or technical boundaries.

### Safety examples

- unresolved blocking unknowns stop generation
- unknown chip identity stops flash
- unclear pin mapping blocks related code generation
- boot/security/core clock modifications are high risk by default
- Oracle change requires manual approval and baseline reconfirmation
- insufficient evidence blocks high-risk repair

## 17. Three-Axis Compatibility Model

V1 compatibility is defined by three primary axes:

- architecture
- scenario
- capability

### 17.1 Architecture

- formal: ARM Cortex-M
- future-ready: RISC-V MCU

### 17.2 Scenario

- formal: BareMetal
- formal: FreeRTOS

### 17.3 Capability

- C1
- C2
- C3

Chip-specific detail belongs in chip profiles, not in the orchestrator.

## 18. Chip Profile Strategy

Chip profiles must at least describe:

- vendor
- family
- exact model
- package
- Flash/RAM
- clock/resource tier
- startup/vector characteristics
- debug/flash backend support
- known hardware limitations
- recommended capability mapping

Formal V1 emphasis:

- STM32F1/F0 -> C1
- STM32F4/G4 -> C2
- STM32H7 -> C3

## 19. Effective Profile

Execution must use an effective profile synthesized in this order:

`Safety -> Platform -> Architecture -> Scenario -> Chip -> Capability -> Governance -> Project`

It must expose:

- support level
- automation limits
- repair limits
- approval requirements
- toolchain/backend permissions
- dangerous action handling
- active rule explanations

## 20. Adapter System

Adapters must be unified and replaceable.

Adapter classes:

- build adapter
- flash/debug adapter
- runtime capture adapter
- verification adapter

Every adapter must emit normalized results rather than raw shell output.

Required normalized dimensions:

- ok
- detail
- backend
- raw log path
- error summary
- execution trace
- timing
- target identity when relevant

## 21. Preflight

Real execution requires preflight checks.

### Flash preflight

- manifest vs actual target consistency
- chip identity
- debug connectivity
- flash address legality
- backend support
- target lock held

### Verify preflight

- serial availability
- serial parameter consistency
- TCP host/port configured
- Oracle readable
- verification script bound

Preflight failure must block progression and produce actionable output.

## 22. Core Artifacts

V1 must formally manage:

- Project Profile
- Target Manifest
- Unknowns Register
- Toolchain Manifest
- Oracle Definition
- AI Execution Manifest
- Effective Profile
- Run Record
- Patch Plan
- Baseline Record
- Snapshot Record
- Rollback Record

All core artifacts must carry schema versioning and be migration-safe.

## 23. Toolchain Manifest

Toolchain Manifest must bind at least:

- ARM GCC version
- OpenOCD version
- ST-Link backend identity/version
- J-Link backend identity/version
- Python version
- verification script version
- critical environment variables
- critical tool paths

Baseline reuse must respect manifest drift.

## 24. Oracle Definition

Oracle Definition must formally describe:

- success criteria
- failure criteria
- timeout windows
- tolerances
- observation-only outputs
- oracle version
- updated by
- update reason

Oracle changes are always high risk and must trigger baseline reconfirmation.

## 25. AI Execution Manifest

AI behavior must be a governed artifact.

It must capture:

- model/provider identity
- prompt version
- enabled roles
- policy context
- profile version

## 26. Run Record

Run Record is the formal execution verdict artifact.

It must cover:

- run id
- final state
- cold start / Phase 0 context
- timeline
- review
- governor
- diagnosis
- repair
- repair attempts
- patch plan summary
- execution trace
- runtime agents
- supervision chain
- evidence
- snapshot / rollback
- recovery
- manifest bindings
- termination reason

It must answer:

- where execution stopped
- why it stopped
- which rule won
- what evidence supports the decision
- why repair was allowed or blocked
- what the last stable point was

## 27. Baseline / Snapshot / Rollback

### Baseline

Trusted successful state bound to:

- toolchain manifest
- Oracle Definition
- AI Execution Manifest

### Snapshot

Captured before important repair attempts.

### Rollback

Rollback unit is one repair attempt, not "the last file edit."

## 28. Lock and Resource Governance

Target lock must protect:

- board target
- debug path
- critical serial resource

Current local locking must remain semantically upgradeable to shared/distributed locking.

## 29. Recovery

Recovery actions must be explicit, not ad hoc:

- reconnect debugger
- reset target
- reconnect serial
- release residual holder process
- rebuild TCP verify path
- request manual power cycle

Each recovery action must define:

- trigger condition
- permission requirement
- post-action evidence recollection

## 30. Upgrade-Safe Boundaries

V1 must freeze the following boundaries:

- stable tool surface
- stable state semantics
- versioned artifact schemas
- capability registration instead of flow rewrites
- replaceable storage backends
- replaceable scheduling backends
- replaceable agent providers

This is how V1 upgrades into enterprise/distributed/multi-agent/multi-architecture form without kernel rewrite.

## 31. Real Hardware Acceptance

V1 release requires real hardware closure, not just mock closure.

Formal boards:

- STM32F1
- STM32F4
- STM32H7

Formal matrix:

- STM32F1 + BareMetal
- STM32F4 + BareMetal
- STM32F4 + FreeRTOS
- STM32H7 + FreeRTOS

## 32. Formal Acceptance Tasks

V1 must pass these tasks:

- Task 0: blocking unknown stop
- Task A: normal success closure
- Task B: build error auto-repair
- Task C: flash/debug chain diagnosis and repair/block
- Task D: serial/TCP mismatch diagnosis and repair/block
- Task E: verification script error classification without false code repair
- Task F: environment or manifest drift handling
- Task G: target lock conflict handling
- Task H: timeout and recovery chain handling
- Task I: Oracle change baseline reconfirmation
- Task J: cold-start first trusted baseline establishment

## 33. Testing Strategy

Four layers are required:

1. contract tests
2. state machine and policy tests
3. adapter and integration tests
4. real hardware acceptance tests

## 34. V1 Release Gate

V1 is release-ready only when all of the following are true:

- support boundary is explicit and truthful
- core governed loop is complete
- review/governor/diagnosis/repair are real and authoritative
- adapters and preflight are formally wired
- dangerous actions are governed
- artifacts are versioned and auditable
- run record is complete enough to explain every key decision
- formal hardware matrix passes
- formal acceptance tasks pass
- Claude/Codex callable surface remains stable

## 35. Implementation Order

1. complete Phase 0 hard gate
2. complete real layered rule resolution
3. complete review and governor authority
4. complete diagnosis and repair behavior
5. complete adapters, preflight, lock, timeout, recovery
6. complete artifact and audit coverage
7. complete formal hardware acceptance
8. complete documentation and support-boundary alignment

## 36. Final Statement

This V1 is complete only when it is:

- rigorous
- correct
- usable
- iterable

inside its formal support boundary,
and when future growth to enterprise collaboration, distributed scheduling, multi-agent orchestration,
and broader architecture/chip support can happen by extension rather than V1 kernel rewrite.
