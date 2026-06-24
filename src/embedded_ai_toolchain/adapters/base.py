from dataclasses import dataclass

from embedded_ai_toolchain.adapters.contract import AdapterContract


@dataclass(slots=True)
class StepResult:
    ok: bool
    detail: str


class AdapterBundle:
    def adapter_contract(self) -> AdapterContract:
        raise NotImplementedError

    def establish_baseline(self) -> StepResult:
        raise NotImplementedError

    def review(self) -> StepResult:
        raise NotImplementedError

    def build(self) -> StepResult:
        raise NotImplementedError

    def flash(self) -> StepResult:
        raise NotImplementedError

    def verify(self) -> StepResult:
        raise NotImplementedError
