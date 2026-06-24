from pathlib import Path

from embedded_ai_toolchain.tool_entrypoints import run_feature_intake_tool


def test_run_feature_intake_tool_blocks_display_game_without_required_hardware_facts(tmp_path: Path) -> None:
    payload = run_feature_intake_tool(
        {
            "project_root": str(tmp_path),
            "feature_goal": "Implement a dinosaur jump game on OLED",
            "feature_type": "display_game",
            "acceptance_mode": None,
        }
    )

    assert payload["can_proceed"] is False
    assert payload["next_action"] == "resolve_unknowns"
    assert "display_controller" in payload["blocking_unknown_keys"]
    assert "display_bus" in payload["blocking_unknown_keys"]
    assert "jump_input" in payload["blocking_unknown_keys"]
    assert payload["confirmed_facts"]["feature_type"] == "display_game"


def test_run_feature_intake_tool_accepts_complete_display_game_request(tmp_path: Path) -> None:
    payload = run_feature_intake_tool(
        {
            "project_root": str(tmp_path),
            "feature_goal": "Implement a dinosaur jump game on OLED",
            "feature_type": "display_game",
            "acceptance_mode": "serial_pattern",
            "display_controller": "SSD1306",
            "display_bus": "i2c",
            "display_resolution": "128x64",
            "display_pins": {"scl": "PB6", "sda": "PB7"},
            "serial_port": "COM7",
            "serial_expect": "GAME:READY",
            "input_bindings": {
                "jump": {
                    "mode": "single",
                    "pins": ["PA0"],
                    "active_level": "low",
                }
            },
        }
    )

    assert payload["can_proceed"] is True
    assert payload["blocking_unknown_keys"] == []
    assert payload["next_action"] == "proceed_to_contract"
    assert payload["confirmed_facts"]["display_controller"] == "SSD1306"
    assert payload["confirmed_facts"]["serial_expect"] == "GAME:READY"
    assert payload["confirmed_facts"]["input_bindings"]["jump"]["pins"] == ["PA0"]
    assert payload["confirmed_facts"]["input_bindings"]["jump"]["active_level"] == "low"
    assert payload["confirmed_facts"]["suggested_acceptance_target"] == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
    }


def test_run_feature_intake_tool_accepts_legacy_input_keys_for_backward_compatibility(tmp_path: Path) -> None:
    payload = run_feature_intake_tool(
        {
            "project_root": str(tmp_path),
            "feature_goal": "Implement a dinosaur jump game on OLED",
            "feature_type": "display_game",
            "acceptance_mode": "serial_pattern",
            "display_controller": "SSD1306",
            "display_bus": "i2c",
            "display_resolution": "128x64",
            "display_pins": {"scl": "PB6", "sda": "PB7"},
            "serial_port": "COM7",
            "serial_expect": "GAME:READY",
            "input_keys": {"jump": "PA0"},
        }
    )

    assert payload["can_proceed"] is True
    assert payload["confirmed_facts"]["input_bindings"]["jump"]["pins"] == ["PA0"]


def test_run_feature_intake_tool_blocks_display_game_manual_observation_in_full_auto_mode(tmp_path: Path) -> None:
    payload = run_feature_intake_tool(
        {
            "project_root": str(tmp_path),
            "feature_goal": "Implement a dinosaur jump game on OLED",
            "feature_type": "display_game",
            "acceptance_mode": "lcd_manual_observation",
            "display_controller": "SSD1306",
            "display_bus": "i2c",
            "display_resolution": "128x64",
            "display_pins": {"scl": "PB6", "sda": "PB7"},
            "input_keys": {"jump": "PA0"},
        }
    )

    assert payload["can_proceed"] is False
    assert "machine_observable_acceptance" in payload["blocking_unknown_keys"]
