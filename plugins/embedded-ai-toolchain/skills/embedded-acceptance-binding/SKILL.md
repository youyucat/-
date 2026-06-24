---
name: embedded-acceptance-binding
description: Bind each embedded code batch to an explicit functional acceptance target before execution.
---

You must use this skill before a generated batch is allowed into build/flash/verify.

Accepted V1 target shapes:
- serial pattern
- serial request/response
- TCP message pattern
- governed LCD oracle contract shape
- manual checkpoint

Execution target:
- the bound acceptance target must be carried into `embedded_ai_toolchain.tool_entrypoints.run_loop_tool`
- when the acceptance target is a manual checkpoint such as LCD/OLED observation, the final acceptance result must be persisted through `embedded_ai_toolchain.tool_entrypoints.record_feature_acceptance_tool`

Hard rules:
- every batch must have an acceptance target
- compile success alone is not sufficient acceptance
- manual observation written only in prose is not sufficient acceptance
- display-facing features must prefer machine-observable acceptance, typically structured serial telemetry, over manual checkpoints
- if the batch cannot be tied to a verifiable target, you must stop and refine the contract

Execution rule:
- you must carry the declared acceptance target into the later verification flow instead of recreating it ad hoc after code generation
- if manual observation is required, you must convert the result into a structured artifact under `.embedded_ai/reports/` instead of leaving it in chat history
