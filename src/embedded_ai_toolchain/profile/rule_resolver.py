from embedded_ai_toolchain.contracts.policy_decision import LayeredPolicyDecision


class RuleResolver:
    def resolve(
        self,
        action: str,
        safety: dict[str, bool],
        scenario: dict[str, bool],
        capability: dict[str, bool],
        governance: dict[str, bool],
        project: dict[str, bool],
    ) -> LayeredPolicyDecision:
        evaluated_layers = ["safety", "scenario", "capability", "governance", "project"]
        for layer, rules, reason in (
            ("safety", safety, "blocked by safety rule"),
            ("scenario", scenario, "blocked by scenario rule"),
            ("capability", capability, "blocked by chip capability rule"),
            ("governance", governance, "blocked by governance rule"),
            ("project", project, "blocked by project rule"),
        ):
            if action in rules and rules[action] is False:
                return LayeredPolicyDecision(
                    action=action,
                    allowed=False,
                    requires_approval=False,
                    winning_layer=layer,
                    reason=reason,
                    evaluated_layers=evaluated_layers,
                )
        return LayeredPolicyDecision(
            action=action,
            allowed=True,
            requires_approval=False,
            winning_layer="default",
            reason="allowed",
            evaluated_layers=evaluated_layers,
        )
