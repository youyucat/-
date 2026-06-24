---
name: embedded-oracle
description: Evaluate whether oracle-definition changes are allowed and whether baseline reconfirmation is required.
---

Use this skill when an agent needs to judge a verification-standard change before continuing generation, repair, or final acceptance.

Call target:
- `embedded_ai_toolchain.tool_entrypoints.run_oracle_tool`

Required inputs:
- `require_approval`
- `changed`

Expected outputs:
- `may_update`
- `requires_baseline_reconfirmation`
- `next_action`
- `summary`

Execution rules:
- Treat oracle-definition changes as governed actions, not inline script edits.
- If the verification standard changed, require explicit baseline reconfirmation before trusting later pass/fail results.

Stop conditions:
- If `may_update=false`, stop and request approval before modifying oracle-related assets.
- If `requires_baseline_reconfirmation=true`, stop the normal success path until baseline reconfirmation is complete.

Completion rule:
- Only proceed without extra baseline work when `may_update=true` and `requires_baseline_reconfirmation=false`.
