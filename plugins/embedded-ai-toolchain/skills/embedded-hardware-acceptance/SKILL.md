---
name: embedded-hardware-acceptance
description: Record and govern the formal real-hardware matrix used to evaluate V1 release readiness.
---

You must use this skill when a real hardware validation result changes the formal support matrix.

Required execution target:
- persist the matrix update through `embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_tool`
- when a successful real run report already exists, you should prefer `embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_from_report_tool`

Artifact target:
- the formal real-hardware matrix must be written to `.embedded_ai/reports/hardware_acceptance_matrix.json`

Hard rules:
- you must update only declared formal matrix targets
- you must not mark release readiness from prose alone
- you must persist structured hardware results before claiming the matrix changed
- if any formal target is still incomplete, you must not claim release-ready
- if evidence is missing for a target, you must stop and leave that target incomplete

Execution rule:
- after persisting the matrix, you must read the returned `release_gate` result and use it as the source of truth for release-readiness claims
- you must not promote mock or dry-run reports into the formal real-hardware matrix
