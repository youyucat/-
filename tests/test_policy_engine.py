from embedded_ai_toolchain.policy.engine import PolicyEngine


def test_governance_does_not_override_chip_limit() -> None:
    engine = PolicyEngine()
    decision = engine.allow_action(
        action="heavy_runtime_logging",
        scenario_rules={"heavy_runtime_logging": True},
        capability_rules={"heavy_runtime_logging": False},
        governance_rules={"heavy_runtime_logging": True},
    )

    assert decision.allowed is False
    assert decision.requires_approval is False


def test_checkpoint_governance_requires_approval_for_execute_loop() -> None:
    engine = PolicyEngine()
    decision = engine.allow_action(
        action="execute_loop",
        scenario_rules={"execute_loop": True},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "checkpoint"},
    )

    assert decision.allowed is True
    assert decision.requires_approval is True
    assert decision.reason == "approval required by checkpoint governance"


def test_dangerous_action_requires_approval_even_when_other_rules_allow() -> None:
    engine = PolicyEngine()
    decision = engine.allow_action(
        action="update_oracle_definition",
        scenario_rules={"update_oracle_definition": True},
        capability_rules={"update_oracle_definition": True},
        governance_rules={"mode": "full_auto"},
    )

    assert decision.allowed is True
    assert decision.requires_approval is True
    assert decision.reason == "approval required for dangerous action"


def test_governance_cannot_reenable_blocked_repair_action() -> None:
    engine = PolicyEngine()
    decision = engine.allow_action(
        action="apply_repair",
        scenario_rules={"apply_repair": True},
        capability_rules={"apply_repair": False},
        governance_rules={"mode": "full_auto", "apply_repair": True},
    )

    assert decision.allowed is False
    assert decision.requires_approval is False
    assert decision.reason == "blocked by chip capability rule"


def test_checkpoint_governance_does_not_reask_after_explicit_approval() -> None:
    engine = PolicyEngine()
    decision = engine.allow_action(
        action="execute_loop",
        scenario_rules={"execute_loop": True},
        capability_rules={"execute_loop": True},
        governance_rules={"mode": "checkpoint", "approval_granted": True},
    )

    assert decision.allowed is True
    assert decision.requires_approval is False
    assert decision.reason == "allowed"
