---
name: embedded-repair
description: Apply governed repair decisions from a structured diagnosis result and return the loop to review when allowed.
---

Use this skill only after diagnosis has succeeded and repair scope is explicitly bounded.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.run_repair_tool`

Required inputs:
- `diagnosis_category`
- `diagnosis_summary`
- `diagnosis_source_detail`
- `repair_cycle_count`
- `max_repair_cycles`
- `allowed_scope`

Expected outputs:
- `ok`
- `summary`
- `applied_scope`
- `next_action`
- `budget_exhausted`

Execution rules:
- Never expand repair scope outside `allowed_scope`.
- Never continue repair when the configured repair budget is exhausted.

Stop conditions:
- If `ok=false`, stop the loop and surface the repair decision.
- If `budget_exhausted=true`, stop auto-repair and request manual intervention.

Completion rule:
- Only return control to review when `ok=true` and `next_action=return_to_review`.
