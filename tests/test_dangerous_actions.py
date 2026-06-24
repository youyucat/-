from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_dangerous_flash_layout_change_requires_manual_approval() -> None:
    decision = PolicyEngine().allow_action(
        action="modify_flash_layout",
        scenario_rules={"modify_flash_layout": True},
        capability_rules={"modify_flash_layout": True},
        governance_rules={"mode": "full_auto"},
    )

    assert decision.allowed is True
    assert decision.requires_approval is True
    assert decision.reason == "approval required for dangerous action"
