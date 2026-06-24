from pathlib import Path
import json

from embedded_ai_toolchain.agent_api.loop_api import run_loop
from embedded_ai_toolchain.contracts.change_contract import ChangeContract
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.generation.service import GenerationService
from embedded_ai_toolchain.review.service import ReviewService
from embedded_ai_toolchain.runtime.governance_workspace import GovernanceWorkspace
from embedded_ai_toolchain.tool_entrypoints import build_generation_packet_tool, record_generated_change_tool


def _sample_change_contract() -> ChangeContract:
    return ChangeContract(
        batch_id="uart-status-001",
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        change_intent_by_file={
            "App/uart_cmd.c": "Add STATUS command parser branch",
            "App/uart_cmd.h": "Expose STATUS command entry",
        },
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
        inputs={
            "architecture": "arm",
            "chip_vendor": "st",
            "chip_family": "stm32f4",
            "chip_model": "stm32f411retx",
            "execution_model": "freertos",
            "project_kind": "existing_project",
        },
    )


def test_generation_and_review_services_return_typed_contracts() -> None:
    generation = GenerationService().generate()
    review = ReviewService().review(generated_change=generation.model_dump())

    assert generation.attempted is True
    assert generation.change_intent == "governed embedded loop execution"
    assert review.attempted is True
    assert review.passed is True


def test_generation_service_can_emit_governed_change_contract_metadata() -> None:
    generation = GenerationService().generate(
        feature_goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
    )

    assert generation.feature_goal == "Add UART status reporting"
    assert generation.batch_goal == "Implement parser branch"
    assert generation.allowed_files == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert generation.acceptance_target["type"] == "serial_pattern"


def test_generation_service_can_build_metadata_directly_from_change_contract() -> None:
    contract = _sample_change_contract()

    generation = GenerationService().generate(change_contract=contract)

    assert generation.feature_goal == "Add UART status reporting"
    assert generation.batch_goal == "Implement parser branch"
    assert generation.allowed_files == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert generation.acceptance_target["expect"] == "STATUS:OK"
    assert generation.architecture_profile["execution_model"] == "freertos"
    assert generation.architecture_profile["platform_family"] == "stm32f4"
    assert generation.architecture_profile["layer_model"] == "rtos-layered"
    assert generation.generation_packet["allowed_files"] == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert generation.generation_packet["acceptance_target"]["expect"] == "STATUS:OK"
    assert "App/uart_cmd.c" in generation.generation_packet["change_intent_by_file"]
    assert "allowed_files_scope" in generation.review_packet["required_checks"]
    assert "vendor_layer_protection" in generation.review_packet["required_checks"]
    assert "Do not modify files outside the current allowed_files batch scope." in generation.coding_rules
    assert "Drivers/**" in generation.forbidden_targets
    assert ".embedded_ai/contracts/" in generation.required_workflow_artifacts


def test_public_generation_packet_tool_returns_json_safe_governance_packet() -> None:
    payload = build_generation_packet_tool({"change_contract": _sample_change_contract().model_dump()})

    assert payload["feature_goal"] == "Add UART status reporting"
    assert payload["architecture_profile"]["chip_model"] == "stm32f411retx"
    assert payload["generation_packet"]["change_intent_by_file"]["App/uart_cmd.c"] == "Add STATUS command parser branch"
    assert payload["review_packet"]["required_checks"][-1] == "acceptance_binding"


def test_generation_packet_tool_can_infer_acceptance_target_from_feature_context(tmp_path: Path) -> None:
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

    payload = build_generation_packet_tool(
        {
            "project_root": str(tmp_path),
            "change_contract": {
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
            },
        }
    )

    assert payload["acceptance_target"]["type"] == "serial_pattern"
    assert payload["acceptance_target"]["expect"] == "GAME:READY"
    assert payload["generation_packet"]["acceptance_target"]["expect"] == "GAME:READY"


def test_review_service_rejects_missing_governance_packets() -> None:
    contract = _sample_change_contract()

    review = ReviewService().review(
        generated_change={
            "dangerous_actions": [],
            "impact_scope": ["review", "build"],
            "allowed_files": list(contract.allowed_files),
        },
        change_contract=contract.model_dump(),
    )

    assert review.passed is False
    assert "governance.change_packet.missing" in review.rule_hits


def test_review_service_rejects_forbidden_vendor_paths() -> None:
    contract = _sample_change_contract().model_copy(
        update={
            "allowed_files": [
                "App/uart_cmd.c",
                "Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c",
            ],
            "change_intent_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c": "Illegally patch vendor HAL",
            },
        }
    )
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
    )

    assert review.passed is False
    assert "governance.forbidden_targets.vendor_path" in review.rule_hits


def test_review_service_rejects_missing_change_intent_mapping() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract).model_dump()
    generation["generation_packet"]["change_intent_by_file"] = {
        "App/uart_cmd.c": "Add STATUS command parser branch",
    }

    review = ReviewService().review(
        generated_change=generation,
        change_contract=contract.model_dump(),
    )

    assert review.passed is False
    assert "governance.change_contract.change_intent_incomplete" in review.rule_hits


def test_review_service_rejects_missing_generated_change_record_for_governed_batch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record=None,
    )

    assert review.passed is False
    assert "governance.generated_change_record.missing" in review.rule_hits


def test_review_service_rejects_generated_change_record_scope_mismatch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-001",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd_extra.c"],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd_extra.c": "Unexpected file",
            },
        },
    )

    assert review.passed is False
    assert "governance.generated_change_record.scope_mismatch" in review.rule_hits


def test_review_service_rejects_generated_change_record_batch_id_mismatch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-999",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
        },
    )

    assert review.passed is False
    assert "governance.generated_change_record.batch_id_mismatch" in review.rule_hits


def test_review_service_rejects_generated_change_record_summary_gap() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-001",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
            },
        },
    )

    assert review.passed is False
    assert "governance.generated_change_record.summary_incomplete" in review.rule_hits


def test_review_service_rejects_workspace_diff_mismatch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-001",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "observed_changed_files": ["App/uart_cmd.c"],
            "workspace_diff_available": True,
            "observed_diff": {
                "added": [],
                "modified": ["App/uart_cmd.c"],
                "deleted": [],
            },
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
        },
    )

    assert review.passed is False
    assert "governance.workspace_diff.mismatch" in review.rule_hits


def test_review_service_rejects_workspace_diff_entry_mismatch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-001",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "observed_changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "workspace_diff_available": True,
            "observed_diff": {
                "added": ["App/uart_cmd.h"],
                "modified": ["App/uart_cmd.c"],
                "deleted": [],
            },
            "observed_diff_entries": [
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "before_hash": "hash-a",
                    "after_hash": "hash-b",
                }
            ],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
        },
    )

    assert review.passed is False
    assert "governance.workspace_diff.entries_mismatch" in review.rule_hits


def test_review_service_rejects_patch_hunk_projection_mismatch() -> None:
    contract = _sample_change_contract()
    generation = GenerationService().generate(change_contract=contract)

    review = ReviewService().review(
        generated_change=generation.model_dump(),
        change_contract=contract.model_dump(),
        generated_change_record={
            "batch_id": "uart-status-001",
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "observed_changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "workspace_diff_available": True,
            "observed_diff": {
                "added": ["App/uart_cmd.h"],
                "modified": ["App/uart_cmd.c"],
                "deleted": [],
            },
            "observed_diff_entries": [
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "before_hash": "hash-a",
                    "after_hash": "hash-b",
                },
                {
                    "path": "App/uart_cmd.h",
                    "status": "added",
                    "before_hash": None,
                    "after_hash": "hash-c",
                },
            ],
            "patch_hunks": [
                {
                    "path": "App/uart_cmd.c",
                    "status": "modified",
                    "hunks": [{"removed_lines": ["old"], "added_lines": ["new"], "context_lines": []}],
                }
            ],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
        },
    )

    assert review.passed is False
    assert "governance.patch_hunks.mismatch" in review.rule_hits


def test_run_loop_records_generation_review_and_governor_outputs(tmp_path: Path) -> None:
    app_c = tmp_path / "App" / "uart_cmd.c"
    app_h = tmp_path / "App" / "uart_cmd.h"
    app_c.parent.mkdir(parents=True)
    app_c.write_text("before c\n", encoding="utf-8")
    app_h.write_text("before h\n", encoding="utf-8")
    build_generation_packet_tool(
        {
            "project_root": str(tmp_path),
            "change_contract": _sample_change_contract().model_dump(),
        }
    )
    app_c.write_text("after c\n", encoding="utf-8")
    app_h.write_text("after h\n", encoding="utf-8")
    generated = record_generated_change_tool(
        {
            "project_root": str(tmp_path),
            "batch_id": "uart-status-001",
            "generator": {"agent": "codex", "model": "gpt-5"},
            "changed_files": ["App/uart_cmd.c", "App/uart_cmd.h"],
            "change_summary_by_file": {
                "App/uart_cmd.c": "Add STATUS command parser branch",
                "App/uart_cmd.h": "Expose STATUS command entry",
            },
        }
    )
    result = run_loop(
        LoopRequest(
            success=True,
            cold_start=False,
            target_id="board-a",
            governance_mode="full_auto",
            records_dir=tmp_path / "records",
            locks_dir=tmp_path / "locks",
            change_contract=_sample_change_contract(),
            generated_change_artifact_path=Path(generated["artifact_path"]),
        )
    )

    assert result.run_record_path is not None
    payload = json.loads(result.run_record_path.read_text(encoding="utf-8"))

    assert payload["generation"]["attempted"] is True
    assert payload["generation"]["change_intent"] == "governed embedded loop execution"
    assert payload["generation"]["requires_review"] is True
    assert payload["generation"]["architecture_profile"]["layer_model"] in {"generic-layered", "rtos-layered", "baremetal-layered"}
    assert payload["generation"]["generation_packet"]["allowed_files"] == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert payload["review"]["attempted"] is True
    assert payload["review"]["passed"] is True
    assert payload["governor"]["attempted"] is True
    assert payload["generated_change_record"]["artifact_path"].replace("\\", "/").endswith(
        ".embedded_ai/workflow/generated-changes/uart-status-001.json"
    )
    assert payload["generated_change_record"]["observed_changed_files"] == ["App/uart_cmd.c", "App/uart_cmd.h"]
    assert payload["generated_change_record"]["observed_diff"] == {
        "added": [],
        "modified": ["App/uart_cmd.c", "App/uart_cmd.h"],
        "deleted": [],
    }
    assert len(payload["generated_change_record"]["observed_diff_entries"]) == 2
    assert payload["generated_change_record"]["observed_diff_entries"][0]["before_hash"] != payload["generated_change_record"]["observed_diff_entries"][0]["after_hash"]
    assert len(payload["generated_change_record"]["patch_hunks"]) == 2
    assert payload["generated_change_record"]["patch_hunks"][0]["status"] == "modified"
