from pathlib import Path

import pytest
from pydantic import ValidationError

import embedded_ai_toolchain.tool_entrypoints as tool_entrypoints
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionPlanResponse
from embedded_ai_toolchain.contracts.verification import LcdOracle, SerialOracle, VerificationContract


def test_lcd_oracle_requires_explicit_mode_and_expectation() -> None:
    with pytest.raises(ValidationError):
        LcdOracle()

    with pytest.raises(ValidationError, match="expect_text"):
        VerificationContract(lcd_oracle={"mode": "screen_text"})


def test_lcd_oracle_allows_manual_observation_without_expect_text() -> None:
    contract = VerificationContract(
        lcd_oracle=LcdOracle(mode="manual_observation", capture_source="bench-observer")
    )

    assert contract.lcd_oracle is not None
    assert contract.lcd_oracle.mode == "manual_observation"
    assert contract.lcd_oracle.expect_text is None
    assert contract.lcd_oracle.capture_source == "bench-observer"


def test_verification_contract_rejects_legacy_serial_fields_when_serial_oracle_is_present() -> None:
    with pytest.raises(ValidationError, match="serial_oracle"):
        VerificationContract(
            serial_oracle=SerialOracle(port="COM7", baudrate=115200, request="OV", expect="OK"),
            serial_request="OV",
        )


def test_plan_variant_execution_tool_preserves_verification_contract_payload_as_json_safe_data(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def fake_plan_variant_execution(request):
        captured["verification_contract"] = request.verification_contract
        return VariantExecutionPlanResponse(
            can_execute=False,
            verification_contract=None,
        )

    monkeypatch.setattr(tool_entrypoints, "plan_variant_execution", fake_plan_variant_execution)

    payload = tool_entrypoints.plan_variant_execution_tool(
        {
            "variant_root": str(tmp_path / "variant"),
            "records_dir": str(tmp_path / "records"),
            "locks_dir": str(tmp_path / "locks"),
            "target_id": "board-a",
            "verification_contract": {
                "lcd_oracle": {
                    "mode": "screen_text",
                    "expect_text": "BOOT OK",
                    "capture_source": "uart-mirror",
                }
            },
        }
    )

    assert captured["verification_contract"] is not None
    assert captured["verification_contract"].lcd_oracle is not None
    assert captured["verification_contract"].lcd_oracle.mode == "screen_text"
    assert payload["verification_contract"] == {
        "verification_mode": None,
        "serial_oracle": None,
        "serial_request": None,
        "serial_expect": None,
        "tcp_expect": None,
        "lcd_oracle": {
            "mode": "screen_text",
            "expect_text": "BOOT OK",
            "capture_source": "uart-mirror",
        },
    }
