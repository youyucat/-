from embedded_ai_toolchain.profile.rule_resolver import RuleResolver


def test_rule_resolver_keeps_governance_from_overriding_capability_limits() -> None:
    decision = RuleResolver().resolve(
        action="execute_real_verify",
        safety={"execute_real_verify": True},
        scenario={"execute_real_verify": True},
        capability={"execute_real_verify": False},
        governance={"execute_real_verify": True},
        project={},
    )

    assert decision["allowed"] is False
    assert decision["reason"] == "blocked by chip capability rule"
