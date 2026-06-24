from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_policy_engine_records_governance_approval_as_winning_layer() -> None:
    decision = PolicyEngine().allow_action(
        action="execute_loop",
        scenario_rules={"execute_loop": True, "scenario_supported": True},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "checkpoint", "execute_loop": True},
    )

    assert decision.allowed is True
    assert decision.requires_approval is True
    assert decision.winning_layer == "governance"


def test_policy_engine_records_safety_style_block_over_governance_allow() -> None:
    decision = PolicyEngine().allow_action(
        action="execute_real_flash",
        scenario_rules={"execute_real_flash": True, "scenario_supported": True},
        capability_rules={"execute_real_flash": True},
        governance_rules={"mode": "full_auto", "execute_real_flash": True},
        safety_rules={"execute_real_flash": False},
    )

    assert decision.allowed is False
    assert decision.requires_approval is False
    assert decision.winning_layer == "safety"
    assert decision.reason == "blocked by safety rule"
