from embedded_ai_toolchain.governor.service import GovernorService


def test_governor_service_reports_no_self_approval_or_evidence_hiding_by_default() -> None:
    payload = GovernorService().govern()

    assert payload.attempted is True
    assert payload.self_approval_detected is False
    assert payload.evidence_hidden is False
    assert payload.out_of_order_transition is False


def test_governor_service_returns_typed_blocking_result_for_review_violation() -> None:
    payload = GovernorService().govern(
        review={
            "attempted": True,
            "passed": False,
            "risk_level": "high",
            "must_fix": ["interrupt vector mismatch"],
            "rule_hits": ["safety.review.block_flash"],
        },
        generation={
            "attempted": True,
            "change_intent": "governed embedded loop execution",
            "assumptions": [],
            "impact_scope": ["review", "build"],
            "requires_review": True,
            "requires_governor_clearance": True,
        },
    )

    assert payload.passed is False
    assert payload.violations == ["review_not_cleared"]
    assert payload.blocking_reason == "governor detected policy violation"
