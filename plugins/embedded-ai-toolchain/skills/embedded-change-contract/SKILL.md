---
name: embedded-change-contract
description: Convert a clarified embedded feature request into a strict JSON batch contract before any code generation.
---

You must use this skill after requirement clarification and before any code edits.

Required call target:
- you must call `embedded_ai_toolchain.tool_entrypoints.run_change_contract_tool`

Required output:
- you must produce one JSON change contract for exactly one bounded batch

The contract must include:
- `batch_id`
- `goal`
- `batch_goal`
- `allowed_files`
- `change_intent_by_file`
- `acceptance_target`
- `constraints`
- `risk_level`
- `stop_conditions`

Persistence rule:
- you must persist the contract under `.embedded_ai/contracts/`

Hard rules:
- you must not edit code without a JSON contract
- `allowed_files` must be treated as a whitelist, not a hint
- every file in the whitelist must have a declared intent
- every batch must declare an acceptance target
- if more files are needed, you must stop and request contract expansion
- you must not authorize repository-wide feature edits in one contract

Completion rule:
- you must only hand control to the coding agent after `run_change_contract_tool` has returned a persisted contract artifact
