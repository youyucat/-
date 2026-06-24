---
name: embedded-intake
description: Gather chip, pin map, board, toolchain, and verification facts before any code generation.
---

Use this skill before any code generation, flashing, verification, or auto-repair work.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_intake_tool`

Bootstrap guidance:
- Use bootstrap when the user has an existing STM32CubeMX project and the toolchain must detect project type or generate an acceptance variant.
- Use direct intake when the project is already normalized and no bootstrap step is required.

Required inputs:
- `project_name`
- `project_root`
- `chip_name`
- `package`
- `flash_kb`
- `ram_kb`
- `debug_interface`
- `clock_source`
- `pin_map`
- `toolchain_name`
- `verification_mode`
- `governance_mode`
- `auto_repair_scope`
- `unknowns`
- `baseline_path`

Expected outputs:
- `can_proceed`
- `cold_start`
- `phase0_session_id`
- `unknowns`
- `normalized_project_profile`
- `normalized_target_manifest`
- `phase0`

Stop conditions:
- If any blocking unknown remains, do not start the execution loop.
- If chip identity, pin map, debug interface, or verification path is uncertain, stop and ask the user.
- If a `phase0_session_id` was issued, reuse that intake session while incrementally resolving missing facts.
- If `phase0` is incomplete, do not move to generation or loop execution.

Approval rules:
- Intake does not grant approval for later dangerous actions.
- Intake only determines whether the project can proceed to loop execution.
