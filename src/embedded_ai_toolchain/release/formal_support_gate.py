from embedded_ai_toolchain.contracts.hardware_acceptance import ReleaseGateResult


class FormalSupportGate:
    def evaluate(self, hardware_results: dict[str, bool]) -> ReleaseGateResult:
        if not hardware_results or not all(hardware_results.values()):
            return ReleaseGateResult(
                release_ready=False,
                reasons=["real hardware matrix incomplete"],
            )
        return ReleaseGateResult(
            release_ready=True,
            reasons=[],
        )
