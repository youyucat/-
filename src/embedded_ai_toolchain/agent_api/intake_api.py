from embedded_ai_toolchain.agent_api.bootstrap_api import run_bootstrap
from embedded_ai_toolchain.agent_api.variant_execution_api import plan_variant_execution
from embedded_ai_toolchain.contracts.bootstrap import BootstrapRequest
from embedded_ai_toolchain.contracts.intake import IntakeRequest, IntakeResponse
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionRequest
from embedded_ai_toolchain.domain.enums import UnknownSeverity
from embedded_ai_toolchain.domain.models import ProjectProfile, TargetManifest
from embedded_ai_toolchain.domain.models import UnknownItem
from embedded_ai_toolchain.intake.session_service import IntakeSessionService
from embedded_ai_toolchain.intake.service import IntakeService


def run_intake(request: IntakeRequest) -> IntakeResponse:
    service = IntakeService()
    session_service = IntakeSessionService()
    profile = ProjectProfile(
        schema_version="1.0",
        project_name=request.project_name,
        project_root=request.project_root,
        scenario=request.scenario,
        governance_mode=request.governance_mode,
        toolchain_name=request.toolchain_name,
        verification_mode=request.verification_mode,
        auto_repair_scope=request.auto_repair_scope,
    )
    target = TargetManifest(
        schema_version="1.0",
        chip_name=request.chip_name,
        package=request.package,
        flash_kb=request.flash_kb,
        ram_kb=request.ram_kb,
        debug_interface=request.debug_interface,
        clock_source=request.clock_source,
        pin_map=request.pin_map,
    )
    evaluation = service.evaluate_unknowns(request.unknowns, conflict_keys=request.conflict_keys)
    session = session_service.persist_phase0_session(
        project_name=request.project_name,
        project_root=request.project_root,
        blocking_unknown_keys=evaluation.blocking_keys,
        phase0_complete=evaluation.can_proceed,
    )
    phase0 = session_service.build_phase0_record(request.baseline_path)
    baseline_candidate = session_service.build_baseline_candidate(request.baseline_path)
    if not evaluation.can_proceed:
        return IntakeResponse(
            can_proceed=False,
            cold_start=request.baseline_path is None,
            phase0_session_id=session.session_id,
            blocking_unknown_keys=evaluation.blocking_keys,
            next_action="resolve_unknowns",
            unknowns=request.unknowns,
            normalized_project_profile=profile,
            normalized_target_manifest=target,
            phase0=phase0,
            baseline_candidate=baseline_candidate,
        )

    context = service.build_context(
        project_profile=profile,
        target_manifest=target,
        unknowns=request.unknowns,
        baseline_path=request.baseline_path,
        conflict_keys=request.conflict_keys,
    )
    return IntakeResponse(
        can_proceed=True,
        cold_start=context.cold_start,
        phase0_session_id=session.session_id,
        blocking_unknown_keys=[],
        next_action="proceed_to_loop",
        unknowns=request.unknowns,
        normalized_project_profile=context.project_profile,
        normalized_target_manifest=context.target_manifest,
        phase0=phase0,
        baseline_candidate=baseline_candidate,
    )


def run_bootstrap_and_intake(request: BootstrapRequest) -> dict[str, object]:
    bootstrap = run_bootstrap(request)
    target_root = bootstrap.variant_path or request.project_root
    bootstrap_unknowns: list[UnknownItem] = []
    if bootstrap.classification == "no_project_detected":
        bootstrap_unknowns = [
            UnknownItem(
                schema_version="1.0",
                key="chip_name",
                severity=UnknownSeverity.BLOCKING,
                question="Confirm the exact target chip before generation, flash, or verification.",
            ),
            UnknownItem(
                schema_version="1.0",
                key="package",
                severity=UnknownSeverity.BLOCKING,
                question="Confirm the package and available pins for the managed acceptance project.",
            ),
            UnknownItem(
                schema_version="1.0",
                key="memory_size",
                severity=UnknownSeverity.BLOCKING,
                question="Confirm flash and RAM capacity for the selected target.",
            ),
            UnknownItem(
                schema_version="1.0",
                key="verification_contract",
                severity=UnknownSeverity.BLOCKING,
                question="Confirm serial and TCP verification constraints for the generated acceptance project.",
            ),
        ]
    elif bootstrap.classification == "unsupported":
        bootstrap_unknowns = [
            UnknownItem(
                schema_version="1.0",
                key="project_family",
                severity=UnknownSeverity.BLOCKING,
                question="Select a single supported project root before planning execution.",
            )
        ]

    intake = run_intake(
        IntakeRequest(
            project_name=target_root.name,
            project_root=target_root,
            scenario=bootstrap.detection.scenario,
            chip_name=bootstrap.detection.chip_name or "UNKNOWN",
            package=bootstrap.detection.package or "UNKNOWN",
            flash_kb=bootstrap.detection.flash_kb or 1,
            ram_kb=bootstrap.detection.ram_kb or 1,
            debug_interface="swd",
            clock_source=bootstrap.detection.clock_source or "unknown",
            pin_map={},
            toolchain_name=bootstrap.backend_match.build_backend or "unknown",
            verification_mode="serial+tcp",
            governance_mode="checkpoint",
            auto_repair_scope=["build_config"],
            unknowns=bootstrap_unknowns,
            baseline_path=None,
            conflict_keys=list(bootstrap.detection.conflict_keys),
        )
    )
    return {"bootstrap": bootstrap, "intake": intake}


def run_bootstrap_intake_and_plan_loop(
    request: BootstrapRequest,
    *,
    runtime_inputs: dict[str, object] | None = None,
    records_dir: str | None = None,
    locks_dir: str | None = None,
    target_id: str | None = None,
    governance_mode: str = "full_auto",
    execution_mode: str = "dry_run",
    approval_granted: bool = False,
    requested_real_stages: list[str] | None = None,
    stage_approvals: dict[str, bool] | None = None,
    runner_backend: str = "recording",
) -> dict[str, object]:
    bootstrap_and_intake = run_bootstrap_and_intake(request)
    bootstrap = bootstrap_and_intake["bootstrap"]
    intake = bootstrap_and_intake["intake"]
    if not intake.can_proceed:
        return {
            "bootstrap": bootstrap,
            "intake": intake,
            "loop_plan": None,
        }

    variant_root = bootstrap.variant_path or request.project_root
    if records_dir is None:
        records_dir = str(variant_root / "artifacts" / "run_records")
    if locks_dir is None:
        locks_dir = str(variant_root / "artifacts" / "locks")
    if target_id is None:
        target_id = "bootstrap-target"

    loop_plan = plan_variant_execution(
        VariantExecutionRequest(
            variant_root=variant_root,
            records_dir=records_dir,
            locks_dir=locks_dir,
            target_id=target_id,
            governance_mode=governance_mode,
            execution_mode=execution_mode,
            approval_granted=approval_granted,
            requested_real_stages=list(requested_real_stages or []),
            stage_approvals=dict(stage_approvals or {}),
            runner_backend=runner_backend,
            runtime_inputs=dict(runtime_inputs or {}),
        )
    )
    return {
        "bootstrap": bootstrap,
        "intake": intake,
        "loop_plan": loop_plan,
    }
