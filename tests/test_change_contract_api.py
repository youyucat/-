from embedded_ai_toolchain.tool_entrypoints import run_change_contract_tool
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace


def test_run_change_contract_tool_returns_json_safe_contract_payload() -> None:
    payload = run_change_contract_tool(
        {
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_intent_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        }
    )

    assert payload["batch_id"] == "uart-status-001"
    assert payload["acceptance_target"]["type"] == "serial_pattern"
    assert payload["allowed_files"] == ["App/uart_cmd.c", "App/uart_cmd.h"]


def test_run_change_contract_tool_persists_contract_into_governance_workspace(tmp_path) -> None:
    payload = run_change_contract_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "goal": "Add UART status reporting",
            "batch_goal": "Implement parser branch",
            "allowed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_intent_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
            "acceptance_target": {"type": "serial_pattern", "expect": "STATUS:OK"},
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        }
    )

    normalized = payload["artifact_path"].replace("\\", "/")
    assert normalized.endswith(".embedded_ai/contracts/uart-status-001.json")


def test_run_change_contract_tool_can_infer_acceptance_target_from_feature_context(tmp_path) -> None:
    GovernanceWorkspace(tmp_path).write_feature_context(
        {
            "can_proceed": True,
            "blocking_unknown_keys": [],
            "next_action": "proceed_to_contract",
            "unknowns": [],
            "confirmed_facts": {
                "project_root": str(tmp_path),
                "feature_goal": "Implement a dinosaur jump game on OLED",
                "feature_type": "display_game",
                "acceptance_mode": "serial_pattern",
                "serial_port": "COM7",
                "serial_expect": "GAME:READY",
                "suggested_acceptance_target": {
                    "type": "serial_pattern",
                    "expect": "GAME:READY",
                },
            },
        }
    )

    payload = run_change_contract_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "oled-game-001",
            "goal": "Implement a dinosaur jump game on OLED",
            "batch_goal": "Render startup and game-ready state",
            "allowed_files": ["App/game.c"],
            "change_intent_by_file": {
                "App/game.c": "Render startup and emit structured game-ready telemetry",
            },
            "constraints": ["Do not modify vendor HAL"],
            "risk_level": "medium",
            "stop_conditions": ["If more files are needed, stop and expand contract"],
        }
    )

    assert payload["acceptance_target"] == {
        "type": "serial_pattern",
        "expect": "GAME:READY",
        "request": None,
        "host": None,
        "port": None,
        "oracle_name": None,
    }
