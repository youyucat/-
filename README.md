# Embedded AI Toolchain

This repository contains the first callable V1 kernel of an embedded AI toolchain for personal developers.

V1 priority:
- rigorous
- correct
- usable

V1 product surface is split into two layers:
- `CLI`: the main end-user entrypoint for existing project onboarding, governance artifact creation, inspection, contract persistence, and loop execution.
- `skills + callable entrypoints`: the strict governance layer for Claude/Codex style agents.

The kernel remains exposed through stable Python entrypoints instead of direct calls into internal orchestration modules.

## CLI Usage

Install the package in editable mode:

```powershell
python -m pip install -e .[dev]
```

Primary commands:

```powershell
embedded-ai init F:\project
embedded-ai inspect F:\project
embedded-ai feature-intake F:\project --file F:\project\feature_request.json --interactive
embedded-ai contract F:\project --file F:\project\contract.json
embedded-ai run F:\project --adapter-mode mock --contract-file F:\project\contract.json
embedded-ai feature-acceptance F:\project --file F:\project\feature_acceptance.json
embedded-ai hardware-acceptance F:\project --file F:\project\hardware_matrix.json
embedded-ai hardware-acceptance-from-report F:\project --report-file F:\project\report.json --updated-by tester
embedded-ai doctor F:\project
```

Command roles:
- `init`: create `.embedded_ai/` plus root `AGENTS.md` and `CLAUDE.md` bridges.
- `inspect`: detect project family, persist normalized context, and snapshot workflow facts.
- `feature-intake`: reduce a feature request into explicit hardware and acceptance facts, actively ask follow-up questions when facts are missing, and persist structured bindings such as `input_bindings.jump.mode/pins/active_level` into `.embedded_ai/context/feature-current.json`.
- for display-facing features such as OLED/LCD games, `feature-intake` now treats machine-observable acceptance as the default requirement and pushes callers toward structured serial telemetry rather than manual observation.
- `contract`: persist a governed batch contract into `.embedded_ai/contracts/` only after feature intake is complete.
- when `feature-intake` has already produced a machine-observable `suggested_acceptance_target`, the public contract/generation entrypoints can reuse it automatically instead of requiring callers to restate the same target by hand.
- the planning layer also reuses that same `suggested_acceptance_target` to derive an effective `verification_contract` and final `run_loop` verification parameters whenever the caller did not override them explicitly.
- diagnosis, repair, and patch-plan artifacts now preserve the active acceptance contract as structured evidence, so later auto-repair steps remain bound to the same verification target instead of drifting.
- `run`: execute the mock loop now, or auto-plan a real existing project through bootstrap + planning when `adapter_mode=real`.
- `feature-acceptance`: persist a structured feature-level acceptance result, especially for manual LCD/OLED observation flows that cannot be closed by generic runtime capture alone.
- `hardware-acceptance`: persist formal real-hardware matrix results into `.embedded_ai/reports/hardware_acceptance_matrix.json` and evaluate release gate state.
- `hardware-acceptance-from-report`: promote a successful real execution report into the formal hardware matrix when it qualifies as real `build + flash + verify` evidence.
- `doctor`: report local tool availability and project-facing readiness.

Real-run promotion rule:
- when a governed run produces a successful real execution report with `adapter_mode=real`, `execution_mode=execute`, and `build/flash/verify=execute`, V1 automatically promotes that report into `.embedded_ai/reports/hardware_acceptance_matrix.json`
- mock, dry-run, or partial-stage reports do not auto-promote into the formal matrix
- the same promotion result is also returned through `run_loop` / `run_loop_tool` as `hardware_acceptance`, and is mirrored into the run record/report for single-call closure

Feature-level manual closure rule:
- display-facing features should default to machine-observable acceptance, typically structured serial telemetry such as `GAME:READY` or request/response probes
- `lcd_manual_observation` remains only as a governed fallback artifact path into `.embedded_ai/reports/feature_acceptance_current.json`
- fallback manual closure must not be treated as the default full-auto path and must not implicitly mutate the platform-wide formal hardware matrix
- the formal hardware matrix remains a stricter product-level release artifact

## Support Boundary

Current caller-facing support contract:

- `formal support`: ARM Cortex-M projects within the current V1 support matrix, especially `baremetal` and `freertos` scenarios on the currently recognized STM32 families.
- `experimental support`: projects that fit the callable surface but fall outside the formal chip matrix or have only partial runtime confidence.
- `manual-only`: scenarios where the platform may still provide conservative diagnosis artifacts, but must not be treated as a full autonomous closure path.

Training boundary:

- V1 core does not include a generic model-training pipeline.
- dataset collection, labeling, training, export, and evaluation remain project-level responsibilities because they depend on task-specific input modality, labeling strategy, and deployment constraints.
- the governed toolchain may consume training outputs such as model files, label maps, normalization metadata, and deployment manifests, but it must not claim that one built-in training script can cover arbitrary embedded ML tasks.
- if a project needs training automation, it should be added as a separate project-side recipe, plugin, skill, or external workflow that produces a stable handoff artifact contract for the core toolchain.
- the recommended handoff contract is: `model artifact + labels + preprocessing metadata + evaluation metrics + deployment constraints`.

Governed LCD oracle support boundary:

- `screen_text`: supported as a governed contract shape through `verification_contract.lcd_oracle`, but runtime capture remains project-specific and is not auto-implemented by V1.
- `framebuffer`: accepted as a governed contract shape for future project-specific capture pipelines; V1 does not provide generic framebuffer capture.
- `manual_observation`: allowed as a checkpoint verification mode, but it is not a full-auto closure path.

Release-readiness rule:

- V1 must not be described as `release-ready` until the formal real hardware matrix is completed and passes.

Formal V1 real hardware matrix:

- `stm32f1_baremetal`
- `stm32f4_baremetal`
- `stm32f4_freertos`
- `stm32h7_freertos`

## Claude / Codex Tool Usage

Public callable entrypoints live in `embedded_ai_toolchain.tool_entrypoints`:

- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_bootstrap_and_intake_and_plan_tool`
- `embedded_ai_toolchain.tool_entrypoints.build_generation_packet_tool`
- `embedded_ai_toolchain.tool_entrypoints.record_generated_change_tool`
- `embedded_ai_toolchain.tool_entrypoints.record_feature_acceptance_tool`
- `embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_tool`
- `embedded_ai_toolchain.tool_entrypoints.record_hardware_acceptance_from_report_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_feature_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_change_contract_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_intake_tool`
- `embedded_ai_toolchain.tool_entrypoints.plan_variant_execution_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_loop_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_oracle_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_diagnosis_tool`
- `embedded_ai_toolchain.tool_entrypoints.run_repair_tool`

`plan_variant_execution_tool` also accepts an optional structured `verification_contract` payload. Current scaffolding preserves that contract for callers without claiming generic LCD runtime automation.

`run_change_contract_tool` is the public entrypoint for the V1 JSON batch contract used to govern external code generation before loop execution.

`build_generation_packet_tool` converts an approved change contract into a structured code generation packet containing `architecture_profile`, `coding_rules`, `generation_packet`, `review_packet`, `forbidden_targets`, and required governance artifact paths.

`record_generated_change_tool` persists the external model's generated change summary under `.embedded_ai/workflow/generated-changes/` before review and loop handoff.

`record_feature_acceptance_tool` persists a structured feature-level acceptance artifact under `.embedded_ai/reports/feature_acceptance_current.json` and is the governed entrypoint for manual observation closure.

`record_hardware_acceptance_tool` persists formal hardware-matrix evidence under `.embedded_ai/reports/hardware_acceptance_matrix.json` and computes the current release gate result from the declared V1 formal targets.

`record_hardware_acceptance_from_report_tool` upgrades a qualifying real run report into formal matrix evidence by inferring the matching V1 target from the project and only accepting successful `real + execute + build/flash/verify=execute` reports.

Skills should sit above these entrypoints and constrain generation, review, and approval flow. The CLI is the user-facing driver; skills are the high-constraint orchestration layer.

## Governance Workspace

Recommended project-side governance artifacts live under:

- `.embedded_ai/context/`
- `.embedded_ai/workflow/`
- `.embedded_ai/workflow/generated-changes/`
- `.embedded_ai/contracts/`
- `.embedded_ai/reports/`
- `.embedded_ai/reports/feature_acceptance_history/`
- `.embedded_ai/variants/`

This keeps governance facts, contracts, reports, and managed variants out of vendor source directories.

## Bootstrap

The toolchain can now detect supported STM32CubeMX project families and generate a managed acceptance variant when a source project is not directly ready for the governed loop.

- source projects remain read-only by default
- acceptance variants live under `.embedded_ai/variants/`
- Phase 0 remains the hard gate after bootstrap

Recommended call order:

1. Run `run_bootstrap_tool` or `run_bootstrap_and_intake_tool` when the user has an existing STM32CubeMX project or needs a managed acceptance variant.
2. Run `run_intake_tool` for direct Phase 0 intake when the project is already known to be ready.
3. Stop if blocking unknowns remain or if `can_proceed=false`.
4. Run `build_generation_packet_tool` after contract approval and before any external model generates code.
5. After code generation, persist the generated batch summary with `record_generated_change_tool`.
6. Run `run_loop_tool` only after intake is complete.
7. If `requires_approval=true`, stop and wait for explicit user approval.
8. If verify fails, run diagnosis before any repair action.
9. Run repair only inside the declared scope and repair budget.

## Phase 0

Phase 0 is a hard gate before code generation, flashing, verification, or auto-repair.

Phase 0 output currently includes:

- project intake confirmation
- target confirmation
- constraint confirmation
- baseline confirmation

If chip identity, pin mapping, debug interface, serial path, TCP verification path, or other blocking facts are still unknown, the workflow must stop instead of guessing.

## Loop Semantics

The governed main loop is:

`review -> build -> flash -> verify -> diagnose -> repair -> review`

Rules enforced by the current V1 kernel:

- verify failure must not bypass diagnosis
- repair must not bypass review
- dangerous actions require approval
- real hardware execution requires approval
- target locking is required for physical targets
- unsupported backend capability blocks execution instead of silently degrading
- run records include an explicit runtime supervision chain for author/reviewer/builder/flasher/verifier/diagnosis/repair handoff visibility
- formal release claims must remain blocked until the real hardware acceptance matrix is complete

## Repository Structure

- `src/embedded_ai_toolchain/tool_entrypoints.py`: callable tool surface for Claude/Codex
- `src/embedded_ai_toolchain/agent_api/`: typed request/response APIs under the public entrypoints
- `src/embedded_ai_toolchain/orchestrator/`: state machine and loop executor
- `src/embedded_ai_toolchain/adapters/real/`: ARM GCC, OpenOCD, serial, and TCP command adapters
- `plugins/embedded-ai-toolchain/skills/`: skill wrappers that point to the public tool entrypoints

## Development

Run tests:

```powershell
python -m pytest -v
```

Run CLI smoke check:

```powershell
embedded-ai doctor
```
