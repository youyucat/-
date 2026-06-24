from embedded_ai_toolchain.policy.effective_rules import EffectiveRuleDecision
from embedded_ai_toolchain.safety.dangerous_actions import DANGEROUS_ACTION_CATALOG


class PolicyDecision(EffectiveRuleDecision):
    def __init__(
        self,
        allowed: bool,
        requires_approval: bool,
        reason: str,
        winning_layer: str = "default",
        action: str = "legacy",
        evaluated_layers: list[str] | None = None,
    ) -> None:
        super().__init__(
            action=action,
            allowed=allowed,
            requires_approval=requires_approval,
            winning_layer=winning_layer,
            reason=reason,
            evaluated_layers=evaluated_layers or [],
        )


class PolicyEngine:
    DANGEROUS_ACTIONS = set(DANGEROUS_ACTION_CATALOG)
    CHECKPOINT_ACTIONS = {"execute_loop", "apply_repair"}
    EXECUTION_ACTIONS = {"execute_real_loop", "execute_real_flash", "execute_real_verify"}
    EVALUATED_LAYERS = ["safety", "scenario", "capability", "governance"]

    def allow_action(
        self,
        action: str,
        scenario_rules: dict[str, bool],
        capability_rules: dict[str, bool],
        governance_rules: dict[str, bool | str],
        safety_rules: dict[str, bool] | None = None,
    ) -> EffectiveRuleDecision:
        safety_rules = safety_rules or {}

        if action == "verify_not_supported":
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="capability",
                reason="blocked by runner backend capability",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in safety_rules and safety_rules[action] is False:
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="safety",
                reason="blocked by safety rule",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if scenario_rules.get("scenario_supported") is False:
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="scenario",
                reason="blocked by scenario rule",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in capability_rules and capability_rules[action] is False:
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="capability",
                reason="blocked by chip capability rule",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in scenario_rules and scenario_rules[action] is False:
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="scenario",
                reason="blocked by scenario rule",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in governance_rules and governance_rules[action] is False:
            return EffectiveRuleDecision(
                action=action,
                allowed=False,
                requires_approval=False,
                winning_layer="governance",
                reason="blocked by governance rule",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in self.DANGEROUS_ACTIONS:
            return EffectiveRuleDecision(
                action=action,
                allowed=True,
                requires_approval=True,
                winning_layer="safety",
                reason="approval required for dangerous action",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        if action in self.EXECUTION_ACTIONS:
            return EffectiveRuleDecision(
                action=action,
                allowed=True,
                requires_approval=True,
                winning_layer="safety",
                reason="approval required for real hardware execution",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        governance_mode = governance_rules.get("mode")
        if (
            governance_mode == "checkpoint"
            and action in self.CHECKPOINT_ACTIONS
            and governance_rules.get("approval_granted") is not True
        ):
            return EffectiveRuleDecision(
                action=action,
                allowed=True,
                requires_approval=True,
                winning_layer="governance",
                reason="approval required by checkpoint governance",
                evaluated_layers=self.EVALUATED_LAYERS,
            )

        return EffectiveRuleDecision(
            action=action,
            allowed=True,
            requires_approval=False,
            winning_layer="default",
            reason="allowed",
            evaluated_layers=self.EVALUATED_LAYERS,
        )
