from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_engine_blocks_when_safety_conflicts_with_governance_allow() -> None:
    decision = PolicyEngine().allow_action(
        action="flash_target",
        scenario_rules={"flash_target": True},
        capability_rules={"flash_target": True},
        governance_rules={"mode": "full_auto", "flash_target": True},
        safety_rules={"flash_target": False},
    )

    assert decision.allowed is False
    assert decision.winning_layer == "safety"
    assert decision.evaluated_layers == ["safety", "scenario", "capability", "governance"]
