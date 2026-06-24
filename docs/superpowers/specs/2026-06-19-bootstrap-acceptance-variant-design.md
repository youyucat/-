# Embedded AI Toolchain Bootstrap And Acceptance Variant Design

Date: 2026-06-19
Status: Draft for user review
Scope: V1 extension for STM32CubeMX project auto-detection, backend matching, and acceptance-variant generation

## 1. Objective

Add a `0 -> 1 bootstrap` lane to the embedded AI toolchain so that:

- when the user already has a STM32 project, the toolchain can automatically detect project type, chip, build backend, flash backend candidates, and verification readiness
- when the user does not have a project, the toolchain can automatically create a managed acceptance project that is capable of entering the governed toolchain loop
- when an existing project is not directly suitable for the full toolchain loop, the toolchain can generate a managed `acceptance variant` without modifying the user's original project

This capability must remain:

- rigorous
- correct
- usable
- upgrade-safe

## 2. Support Boundary

Formal V1 bootstrap support in this design is limited to:

- STM32CubeMX + Keil MDK projects
- STM32CubeMX + ARM GCC projects
- BareMetal STM32 acceptance flows

Out of scope for this design:

- ESP-IDF auto-bootstrap
- RISC-V auto-bootstrap
- direct in-place mutation of user source projects
- business-feature generation beyond acceptance readiness

Future expansion is expected, but V1 must not pretend to support more than the above.

## 3. Problem Statement

The current toolchain can govern intake, review, build, flash, verify, diagnose, and repair once a project is already shaped into a compatible execution path. It lacks the creativity layer needed to:

- infer structure from a user-provided embedded project
- map that project to an appropriate backend stack
- identify missing execution and verification capability
- automatically produce a controlled derived project when the original project is not yet executable in the toolchain

As a result, the current system behaves like a strict gatekeeper instead of a full project bootstrapper.

## 4. Design Principles

- Original user projects are read-only by default.
- Creativity is allowed only inside managed derived artifacts.
- Bootstrap must not bypass Phase 0 governance.
- Unsupported scenarios must stop explicitly instead of being guessed.
- Derived acceptance projects must be auditable and reproducible.
- V1 must prefer a minimal acceptance path that can fully enter the toolchain loop over feature-rich generated firmware.

## 5. High-Level Architecture

Add a new `bootstrap lane` before Phase 0 intake:

`bootstrap_detect -> bootstrap_classify -> bootstrap_variant(optional) -> phase0_intake -> governed_loop`

The bootstrap lane introduces four new subsystems:

- `project_detector`
- `project_classifier`
- `acceptance_variant_generator`
- `backend_matcher`

Phase 0 remains the single formal gate before the main loop.

## 6. Bootstrap Components

### 6.1 `project_detector`

Purpose:

- scan a project root and extract machine-usable facts

Input:

- `project_root`

Primary discovery targets:

- `.ioc`
- `.uvprojx`
- `Makefile`
- `Core/Src/main.c`
- `.elf`
- `.hex`

Primary extracted facts:

- chip name
- package
- clock source
- enabled peripherals
- project family
- build backend candidate
- flash backend candidates
- UART candidate
- output artifact locations

Expected first-pass project families:

- `cubemx_keil`
- `cubemx_arm_gcc`
- `unknown`

### 6.2 `project_classifier`

Purpose:

- evaluate whether the detected project can directly enter the governed loop or requires a managed derived project

Output states:

- `ready`
- `needs_acceptance_variant`
- `unsupported`
- `no_project_detected`

Readiness checks:

- chip is recognized
- project family is recognized
- build backend is inferable
- flash backend candidate exists
- verification contract exists or can be safely generated

### 6.3 `acceptance_variant_generator`

Purpose:

- create a managed derived project for acceptance execution without modifying the original project

Generation triggers:

- `needs_acceptance_variant`
- `no_project_detected`

Generation policy:

- copy or scaffold only what is necessary for acceptance
- preserve traceability to source project
- record all generated decisions in managed manifests

### 6.4 `backend_matcher`

Purpose:

- map a detected or generated project to an executable backend plan

Initial formal backend mapping:

- `cubemx_keil` -> `Keil + J-Link`
- `cubemx_arm_gcc` -> `ARM GCC + OpenOCD`
- `cubemx_arm_gcc` -> `ARM GCC + ST-Link`
- `cubemx_arm_gcc` -> `ARM GCC + J-Link`

The matcher may produce:

- one winning backend
- one primary backend plus fallbacks
- explicit backend unknowns if runtime tools are unavailable

## 7. Detection Flow

Input:

- `project_root`

Output:

- `bootstrap_discovery_result`

Pipeline:

1. `scan`
2. `fingerprint`
3. `readiness_check`
4. `decision`

### 7.1 `scan`

Find relevant files and directory markers.

### 7.2 `fingerprint`

Interpret:

- `.ioc` for chip, package, clock, and peripheral configuration
- `.uvprojx` for target name, chip, output directory, and Keil target metadata
- `Makefile` for ARM GCC build behavior

### 7.3 `readiness_check`

Determine whether the detected project already supports:

- build
- flash
- verification contract
- traceable runtime behavior

### 7.4 `decision`

Return one of:

- `ready`
- `needs_acceptance_variant`
- `unsupported`
- `no_project_detected`

## 8. Bootstrap State Machine

Bootstrap adds a sub-state-machine ahead of Phase 0:

- `bootstrap_detect`
- `bootstrap_classify`
- `bootstrap_variant`
- `phase0_intake`
- `governed_loop`

Branching:

- `no_project_detected` -> `bootstrap_variant`
- `needs_acceptance_variant` -> `bootstrap_variant`
- `ready` -> `phase0_intake`
- `unsupported` -> stop and emit blocking unknowns

This keeps bootstrap creativity subordinate to governance.

## 9. Acceptance Variant Model

For an existing project:

`<project_root>/.embedded_ai/variants/<variant_id>/`

Recommended first-pass layout:

- `source_snapshot/`
- `project/`
- `contracts/`
- `artifacts/`
- `manifests/`

### 9.1 `source_snapshot/`

Contains extracted or copied source metadata:

- `.ioc` summary
- `.uvprojx` summary
- detector output

### 9.2 `project/`

Contains the actual managed derived project that the toolchain builds, flashes, and verifies.

### 9.3 `contracts/`

Contains:

- verification contract
- serial frame format contract
- TCP bridge contract
- pin-map summary
- backend resolution record

### 9.4 `artifacts/`

Contains:

- build logs
- flash logs
- serial logs
- tcp verification logs

### 9.5 `manifests/`

Contains:

- variant manifest
- build manifest
- flash manifest
- verification manifest

## 10. Acceptance Variant Content

Each generated variant must include:

- a formal variant manifest
- a managed acceptance project
- a `serial + TCP bridge` verification contract
- backend selection records

### 10.1 Variant Manifest

Required fields:

- source project path
- reason for variant creation
- detected project family
- detected chip and scenario
- build backend
- flash backend
- verification mode
- original project mutation policy set to read-only

### 10.2 Acceptance Project Patch Set

The acceptance variant is not a business project. It is a governed acceptance target.

Minimum generated behavior:

- boot sequence
- minimal peripheral init required for verification
- structured serial output
- timing suitable for deterministic verification

### 10.3 Serial + TCP Bridge Contract

The generated firmware emits structured serial frames. A host-side bridge reads those frames and forwards normalized messages into a TCP verification input.

Suggested frame examples:

```text
BOOT:OK;CHIP=STM32F103RC;APP=acceptance;SEQ=1
HEARTBEAT:OK;SEQ=2
HEARTBEAT:OK;SEQ=3
```

The host bridge converts these into a stable verification contract for the toolchain's verify stage.

## 11. Behavior For The Current STM32F103 Example

Given:

- board: STM32F103
- serial: COM4
- project root: `F:\qianrushi\xiangmu\AI-testproject`

Expected first bootstrap classification:

- project family: `cubemx_keil`
- chip: `STM32F103RC`
- scenario: `baremetal`
- decision: `needs_acceptance_variant`

Reasons:

- user project exists
- user project is structurally recognizable
- project currently lacks a complete verification contract
- current project should not be mutated directly

Expected variant behavior:

- derive a managed acceptance project
- record source metadata
- inject structured serial heartbeat behavior into the derived project
- define a TCP bridge verification contract
- match execution to `Keil + J-Link` when the toolchain runtime can resolve those tools

## 12. Error Handling And Fallback Rules

Bootstrap failures must be explicit and non-destructive.

### 12.1 `detect_fail`

- no recognized project markers
- output `no_project_detected`
- allow managed new-project generation

### 12.2 `partial_detect`

- some facts are inferable, others are not
- output `needs_acceptance_variant`
- preserve unresolved items in `bootstrap_unknowns`

### 12.3 `unsafe_patch_risk`

- source structure is abnormal or unsafe to derive from
- output `unsupported`
- do not mutate or derive automatically

### 12.4 `variant_generation_fail`

- variant creation fails
- original project remains untouched
- stop before loop execution

### 12.5 `backend_match_fail`

- project is recognized but runtime tools are unavailable
- remain blocked in governed intake state
- emit actionable unknowns or capability blocks

## 13. API Integration

This design must extend, not replace, the current callable surface.

Recommended new public entrypoints:

- `run_bootstrap_tool`
- `run_bootstrap_and_intake_tool`

### 13.1 `run_bootstrap_tool`

Inputs:

- `project_root`
- optional user preferences

Outputs:

- detection result
- classification result
- generated variant path, if any
- backend match result
- bootstrap unknowns

### 13.2 `run_bootstrap_and_intake_tool`

Behavior:

- bootstrap first
- convert output to an `IntakeRequest`
- reuse existing Phase 0 gating

### 13.3 Loop Integration

`run_loop_tool` should remain focused on execution. It should accept either:

- an original project already classified as `ready`
- a generated acceptance variant

The loop must not care which one is used, only that it receives:

- build backend
- flash backend
- verification contract
- target identity

## 14. No-Project Generation Path

When `no_project_detected` is returned, the toolchain generates a managed STM32 acceptance project rather than failing immediately.

First-pass generation target:

- a baremetal STM32 acceptance project
- shaped to fully run the governed toolchain loop
- default verification mode: `serial + tcp`

This generated project must be treated as a managed acceptance project, not as a substitute for a finished user application.

## 15. Testing Strategy

Required tests for V1 bootstrap:

- detect `cubemx_keil`
- detect `cubemx_arm_gcc`
- classify `ready`
- classify `needs_acceptance_variant`
- classify `unsupported`
- classify `no_project_detected`
- generate acceptance variant without mutating source project
- generate serial frame contract
- map `cubemx_keil` to `Keil + J-Link`
- map `cubemx_arm_gcc` to `ARM GCC + OpenOCD/ST-Link/J-Link`
- propagate bootstrap result into Phase 0 intake

## 16. Implementation Order

1. Implement detector for `.ioc`, `.uvprojx`, and `Makefile`
2. Implement classifier and bootstrap result contract
3. Implement acceptance variant directory and manifest generation
4. Implement minimal managed STM32 baremetal acceptance project generation
5. Implement backend matcher
6. Implement bootstrap callable entrypoints
7. Connect bootstrap output into Phase 0 intake
8. Validate with the STM32F103 Keil project example

## 17. Non-Goals For This Iteration

- direct mutation of original user firmware projects
- ESP32 bootstrap support
- RTOS acceptance variant generation
- business-feature firmware generation
- generic multi-vendor project discovery beyond the formal STM32 boundary

## 18. Result

After this design is implemented, the toolchain will no longer act only as a governed executor. It will also act as a managed project bootstrapper that can:

- recognize existing STM32CubeMX projects
- determine whether they are immediately usable
- derive a safe acceptance variant when they are not
- create a new acceptance project when no project exists
- feed all of that back into the same strict Phase 0 and main loop governance model
