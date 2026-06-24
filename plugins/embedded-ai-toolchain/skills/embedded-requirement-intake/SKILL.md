---
name: embedded-requirement-intake
description: Clarify the user's embedded feature request into explicit engineering facts before any code generation or code edits.
---

You must use this skill before asking Claude/Codex to modify code for an embedded feature request.

Required call order:
- if the project is not yet normalized, you must call `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_tool`
- if the project needs bootstrap plus Phase 0 gating, you must call `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_tool`
- if the project is already normalized, you must call `embedded_ai_toolchain.tool_entrypoints.run_intake_tool`
- after project-level intake is clear, you must call `embedded_ai_toolchain.tool_entrypoints.run_feature_intake_tool` before creating a feature change contract

You must confirm these facts before any code edits:
- project root
- target chip and board
- baremetal vs RTOS scenario
- involved peripherals
- pin mappings
- performance or memory constraints
- verification path
- explicit acceptance target

Hard rules:
- if chip identity is unclear, you must stop
- if pin mapping is unclear, you must stop
- if interface path is unclear, you must stop
- if acceptance path is unclear, you must stop
- you must not allow a free-text feature request to proceed directly to code editing
- you must not skip bootstrap or intake when the project still has unresolved normalization facts

Completion rule:
- you must only proceed to change-contract creation after the feature request has been reduced to explicit engineering facts, `run_feature_intake_tool` reports `can_proceed=true`, and Phase 0 no longer has blocking unknowns
