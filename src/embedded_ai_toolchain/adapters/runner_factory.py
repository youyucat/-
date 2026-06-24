from embedded_ai_toolchain.adapters.command_runner import CommandRunner, RecordingCommandRunner
from embedded_ai_toolchain.adapters.runner_policy import RunnerPolicy


class RunnerFactory:
    def __init__(self, policy: RunnerPolicy | None = None) -> None:
        self.policy = policy or RunnerPolicy()

    def create(
        self,
        adapter_mode: str,
        execution_mode: str,
        approval_granted: bool,
        requested_real_stages: list[str] | None = None,
        stage_approvals: dict[str, bool] | None = None,
        runner_backend: str = "recording",
    ):
        decision = self.policy.decide(
            adapter_mode=adapter_mode,
            execution_mode=execution_mode,
            approval_granted=approval_granted,
            requested_real_stages=requested_real_stages,
            stage_approvals=stage_approvals,
            runner_backend=runner_backend,
        )
        if decision.runner_kind == "none":
            return None
        if decision.runner_kind == "recording":
            return RecordingCommandRunner()
        if decision.runner_kind == "subprocess_real":
            return CommandRunner()
        return None
