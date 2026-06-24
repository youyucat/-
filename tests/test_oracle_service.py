from embedded_ai_toolchain.oracle.service import OracleService


def test_oracle_change_requires_approval() -> None:
    service = OracleService()
    assert service.may_update(require_approval=False) is False


def test_oracle_change_forces_baseline_reconfirmation() -> None:
    service = OracleService()

    assert service.requires_baseline_reconfirmation(changed=True) is True
    assert service.requires_baseline_reconfirmation(changed=False) is False
