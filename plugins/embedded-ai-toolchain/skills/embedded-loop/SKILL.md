---
name: embedded-loop
description: Run the embedded review-build-flash-verify-diagnose-repair loop after intake is complete.
---

Use this skill only after intake has returned `can_proceed=true`.

Support boundary:
- `formal support`: use normal governed loop execution.
- `experimental support`: use the loop conservatively and expect extra review or manual checkpoints.
- `manual-only`: do not present the loop as a full autonomous closure path.
- `release-ready`: do not claim this unless the formal real hardware matrix has been completed outside the loop.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.run_loop_tool`

Required inputs:
- `success` or equivalent mock/adapter execution mode
- `cold_start`
- `target_id`
- `governance_mode`
- `records_dir`
- `locks_dir`

Expected outputs:
- `final_state`
- `requires_approval`
- `approval_reason`
- `next_action`
- `run_record_path`
- `summary`

Execution rules:
- Never bypass diagnosis after verification failure.
- Never bypass review after repair.
- Always use target locking when a physical target is involved.

Stop conditions:
- If `requires_approval=true`, stop and hand control back to the user.
- If `final_state=diagnose`, surface the diagnosis path and do not claim success.
- If `final_state=blocked`, report the blocking reason and required next action.

Completion rule:
- Only treat the loop as complete when `final_state=terminate` and `next_action=complete`.
