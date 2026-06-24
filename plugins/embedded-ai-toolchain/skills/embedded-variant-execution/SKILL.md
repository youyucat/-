---
name: embedded-variant-execution
description: Produce a governed execution plan and stable loop request for a detected acceptance variant or normalized embedded project.
---

Use this skill when the caller already has a managed acceptance variant or normalized project metadata and needs a stable `loop_request` for Claude/Codex tool calling.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.plan_variant_execution_tool`

Required inputs:
- `variant_root`
- `records_dir`
- `locks_dir`
- `target_id`
- `runtime_inputs`

Optional inputs:
- `verification_contract`

Expected outputs:
- `can_execute`
- `missing_inputs`
- `missing_tools`
- `backend_hint`
- `loop_request`
- `verification_contract`

Execution rules:
- Preserve the declared verification contract instead of silently inventing one.
- Surface missing runtime inputs explicitly instead of guessing serial ports, flash backend, or verifier transport.
- Keep planning separate from execution; do not run the loop from inside this skill.

Stop conditions:
- If `can_execute=false`, stop and resolve missing inputs or tools before loop execution.
- If `loop_request` is absent, do not call the loop.

Completion rule:
- Only hand off to `run_loop_tool` when `can_execute=true` and `loop_request` is complete.
