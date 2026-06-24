---
name: embedded-diagnosis
description: Turn failed verification evidence into a structured diagnosis result for the embedded loop.
---

Use this skill after a verification failure and before any repair action.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.run_diagnosis_tool`

Required inputs:
- `timeline`
- `verify_detail`

Expected outputs:
- `ok`
- `summary`
- `category`
- `source_detail`
- `next_action`

Execution rules:
- Never skip diagnosis after a failed verify step.
- Diagnosis must be based on recorded evidence, not guessed from the final failure state alone.

Stop conditions:
- If `ok=false`, stop automated repair and request manual investigation.

Completion rule:
- Only hand off to repair when `ok=true` and `next_action=proceed_to_repair`.
