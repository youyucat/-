class InvalidTransitionError(ValueError):
    pass


class PipelineStateMachine:
    def next_state(self, current_state: str, outcome: str) -> str:
        transitions = {
            ("baseline", "passed"): "review",
            ("baseline", "failed"): "pending_baseline",
            ("verify", "passed"): "terminate",
            ("verify", "failed"): "diagnose",
            ("diagnose", "ready"): "repair",
            ("diagnose", "blocked"): "diagnose",
            ("repair", "done"): "review",
            ("repair", "failed"): "repair",
            ("review", "passed"): "build",
            ("review", "failed"): "terminate",
            ("build", "passed"): "flash",
            ("build", "failed"): "terminate",
            ("flash", "passed"): "verify",
            ("flash", "failed"): "terminate",
        }
        key = (current_state, outcome)
        if key not in transitions:
            raise InvalidTransitionError(f"invalid transition: {current_state=} {outcome=}")
        return transitions[key]
