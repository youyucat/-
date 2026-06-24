from embedded_ai_toolchain.adapters.base import AdapterBundle, StepResult
from embedded_ai_toolchain.adapters.contract import AdapterContract, AdapterPlan


class MockAdapterBundle(AdapterBundle):
    def __init__(self, success: bool) -> None:
        self.success = success

    def adapter_contract(self) -> AdapterContract:
        return AdapterContract(
            plan=AdapterPlan(
                adapter_name="mock",
                doctor=["doctor"],
                inspect=["inspect"],
                build=["build"],
                flash=["flash"],
                verify=["verify"],
                dry_run_supported=True,
            )
        )

    def establish_baseline(self) -> StepResult:
        return StepResult(True, "baseline ready")

    def review(self) -> StepResult:
        return StepResult(True, "review ok")

    def build(self) -> StepResult:
        return StepResult(True, "build ok")

    def flash(self) -> StepResult:
        return StepResult(True, "flash ok")

    def verify(self) -> StepResult:
        return StepResult(self.success, "verify ok" if self.success else "verify failed")
