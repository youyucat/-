from embedded_ai_toolchain.review.service import ReviewService


def test_review_service_blocks_oracle_change_without_manual_approval() -> None:
    result = ReviewService().review(
        generated_change={
            "impact_scope": ["oracle_definition"],
            "dangerous_actions": ["modify_oracle_definition"],
            "manual_approval_granted": False,
        }
    )

    assert result.passed is False
    assert result.must_fix == ["manual approval required for Oracle changes"]
