---
name: embedded-review-gate
description: Review a generated embedded code batch against its contract, architecture rules, and acceptance binding before loop execution.
---

You must use this skill immediately after a coding agent edits files and before build/flash/verify.

Required execution target:
- after this gate passes, you must hand the batch to `embedded_ai_toolchain.tool_entrypoints.run_loop_tool`

Review checks:
- governance packet exists and includes `architecture_profile`, `generation_packet`, `review_packet`, `forbidden_targets`, and `required_workflow_artifacts`
- generated change record exists under `.embedded_ai/workflow/generated-changes/` for the current batch
- only whitelisted files changed
- each file change matches `change_intent_by_file`
- no forbidden directories or vendor layers listed in `forbidden_targets` were touched
- architecture and dependency rules remain intact
- the batch still maps to its declared acceptance target

Artifact rules:
- you must persist review and governor artifacts under `.embedded_ai/contracts/`
- you must persist run outcomes under `.embedded_ai/reports/`
- you must preserve the upstream generated change artifact under `.embedded_ai/workflow/generated-changes/`

Hard rules:
- failed review blocks the batch
- a failed review must block the batch
- if the review fails, you must stop
- you must not bypass review and go straight to compilation or flashing
- if the batch exceeded file scope, you must reject it and regenerate the contract
- if `review_packet` or `generation_packet` is missing, you must reject the batch
- if a path matches `forbidden_targets`, you must reject the batch
- if `change_intent_by_file` is incomplete or mismatched, you must reject the batch

Handoff rule:
- you must only hand work to `run_loop_tool` after this gate passes
