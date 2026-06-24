import pytest

from embedded_ai_toolchain.orchestrator.state_machine import InvalidTransitionError, PipelineStateMachine


def test_validation_failure_must_go_to_diagnosis() -> None:
    sm = PipelineStateMachine()
    next_state = sm.next_state("verify", "failed")
    assert next_state == "diagnose"


def test_invalid_transition_raises_domain_error() -> None:
    sm = PipelineStateMachine()
    with pytest.raises(InvalidTransitionError):
        sm.next_state("build", "ready")
