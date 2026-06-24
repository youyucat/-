from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RunnerDecision:
    policy_action: str
    runner_kind: str
    stage_execution: dict[str, str] | None = None


class RunnerPolicy:
    _ALL_STAGES = ("build", "flash", "verify")
    _BACKEND_STAGE_SUPPORT = {
        "recording": {"build", "flash", "verify"},
        "subprocess_real": {"build", "flash", "verify"},
    }

    def _normalize_requested_stages(
        self,
        requested_real_stages: list[str] | None,
        runner_backend: str,
    ) -> list[str]:
        if requested_real_stages:
            return [stage for stage in self._ALL_STAGES if stage in requested_real_stages]
        if runner_backend == "subprocess_real":
            return ["build"]
        return []

    def _plan_stage_execution(
        self,
        requested_real_stages: list[str] | None,
        stage_approvals: dict[str, bool] | None,
        runner_backend: str,
    ) -> dict[str, str]:
        requested = self._normalize_requested_stages(requested_real_stages, runner_backend)
        approvals = stage_approvals or {}
        supported = self._BACKEND_STAGE_SUPPORT.get(runner_backend, set())
        if not requested_real_stages:
            if runner_backend == "subprocess_real":
                return {
                    "build": "execute",
                    "flash": "dry_run",
                    "verify": "dry_run",
                }
            return {stage: "execute" for stage in self._ALL_STAGES}

        stage_execution = {stage: "dry_run" for stage in self._ALL_STAGES}

        for stage in requested:
            if stage == "verify":
                if stage not in supported:
                    stage_execution[stage] = "unsupported"
                    continue
                if not approvals.get("verify", False):
                    stage_execution[stage] = "await_approval"
                    continue
            if stage == "flash" and not approvals.get("flash", False):
                stage_execution[stage] = "await_approval"
                continue
            if stage in supported:
                stage_execution[stage] = "execute"

        return stage_execution

    def decide(
        self,
        adapter_mode: str,
        execution_mode: str,
        approval_granted: bool,
        requested_real_stages: list[str] | None = None,
        stage_approvals: dict[str, bool] | None = None,
        runner_backend: str = "recording",
    ) -> RunnerDecision:
        if adapter_mode != "real":
            return RunnerDecision(policy_action="execute_loop", runner_kind="none")
        if execution_mode != "execute":
            return RunnerDecision(policy_action="execute_loop", runner_kind="none")
        stage_execution = self._plan_stage_execution(requested_real_stages, stage_approvals, runner_backend)
        if not approval_granted:
            return RunnerDecision(
                policy_action="execute_real_loop",
                runner_kind="none",
                stage_execution=stage_execution,
            )
        if requested_real_stages and stage_execution.get("verify") == "await_approval":
            return RunnerDecision(
                policy_action="execute_real_verify",
                runner_kind=runner_backend,
                stage_execution=stage_execution,
            )
        if requested_real_stages and "await_approval" in stage_execution.values():
            return RunnerDecision(
                policy_action="execute_real_flash",
                runner_kind=runner_backend,
                stage_execution=stage_execution,
            )
        return RunnerDecision(
            policy_action="execute_loop",
            runner_kind=runner_backend,
            stage_execution=stage_execution,
        )
