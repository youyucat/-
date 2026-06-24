---
name: embedded-coding-standards
description: Constrain Claude/Codex code edits with embedded architecture, dependency, safety, and file-scope rules.
---

You must use this skill while generating or editing embedded project code.

Required preparation:
- you must call `embedded_ai_toolchain.tool_entrypoints.build_generation_packet_tool` with the approved change contract before generating code
- you must read the returned `architecture_profile`, `coding_rules`, `generation_packet`, `forbidden_targets`, and `required_workflow_artifacts`
- you must treat `.embedded_ai/context/` and `.embedded_ai/contracts/` as the source of truth for scenario facts and batch scope
- after generation, you must persist a generated change summary with `embedded_ai_toolchain.tool_entrypoints.record_generated_change_tool`
- generated change records must be written under `.embedded_ai/workflow/generated-changes/`

Use the generated packet as the hard boundary:
- `architecture_profile`: execution model, layer model, dependency direction, file roles
- `coding_rules`: mandatory editing rules for this batch
- `generation_packet`: goal, batch goal, allowed_files, change_intent_by_file, constraints, acceptance target
- `forbidden_targets`: vendor/generated trees that must remain read-only unless explicitly allowed
- `required_workflow_artifacts`: governance locations that must be preserved

Hard rules:
- do not modify files outside the current `allowed_files` list
- you must not modify files outside the current `allowed_files` list
- you must implement only the declared `change_intent_by_file`
- you must not cross layers for convenience
- you must not inject dynamic allocation unless the contract explicitly allows it
- you must not modify vendor HAL or generated code unless the contract explicitly allows it
- you must not widen ISR responsibilities to compensate for weak task or service design
- you must preserve the dependency direction declared in `architecture_profile`
- you must keep application logic out of `Drivers/` and `Middlewares/` when they appear in `forbidden_targets`
- you must stop if the packet is missing `architecture_profile` or `generation_packet`
- you must not hand generated code to review without first recording the batch summary in `.embedded_ai/workflow/generated-changes/`

Execution rule:
- if the requested feature cannot be implemented inside the current contract and layer boundaries, you must stop and request a new contract
