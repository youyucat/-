---
name: embedded-bootstrap-planning
description: Detect an existing embedded project or scaffold a managed acceptance variant, then produce a loop-ready plan through the public callable entrypoints.
---

Use this skill when the caller wants the toolchain to start from an existing project root, detect project family, normalize unknowns, and produce a governed loop plan.

Call targets:
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_and_plan_tool`

Execution order:
- Use `run_bootstrap_tool` when the caller only needs project detection or acceptance-variant generation.
- Use `run_bootstrap_and_intake_tool` when the caller needs detection plus Phase 0 gating.
- Use `run_bootstrap_and_intake_and_plan_tool` when the caller wants a loop-ready plan from the same public surface.

Required inputs:
- `project_root`

Optional runtime planning inputs:
- `runtime_inputs`
- `records_dir`
- `locks_dir`
- `target_id`
- `governance_mode`
- `execution_mode`
- `approval_granted`
- `requested_real_stages`
- `stage_approvals`
- `runner_backend`

Expected outputs:
- `bootstrap`
- `intake`
- `loop_plan`

Stop conditions:
- If bootstrap returns `unsupported`, stop and surface the unsupported workspace reason.
- If intake returns `can_proceed=false`, stop and resolve unknowns before planning or loop execution.
- If `loop_plan.can_execute=false`, stop and resolve missing runtime inputs or missing tools before calling the loop.

Completion rule:
- Only hand off to loop execution when `loop_plan.can_execute=true` and a `loop_request` is present.
