from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_blocks_generic_rtos_when_only_freertos_is_formally_supported() -> None:
    decision = PolicyEngine().allow_action(
        action="execute_loop",
        scenario_rules={"scenario_supported": False},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "full_auto"},
    )

    assert decision.allowed is False
    assert decision.reason == "blocked by scenario rule"
