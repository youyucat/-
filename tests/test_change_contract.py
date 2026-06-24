from embedded_ai_toolchain.contracts.change_contract import AcceptanceTarget, ChangeContract


def test_change_contract_model_captures_batch_scope_and_acceptance_target() -> None:
    contract = ChangeContract(
        batch_id="uart-status-001",
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c", "App/uart_cmd.h"],
        change_intent_by_file={
            "App/uart_cmd.c": "Add STATUS command parser branch",
            "App/uart_cmd.h": "Expose STATUS command entry",
        },
        acceptance_target=AcceptanceTarget(type="serial_pattern", expect="STATUS:OK"),
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
    )

    assert contract.batch_id == "uart-status-001"
    assert contract.acceptance_target.type == "serial_pattern"
    assert contract.allowed_files == ["App/uart_cmd.c", "App/uart_cmd.h"]


def test_change_contract_supports_layered_meta_inputs_outputs_shape() -> None:
    contract = ChangeContract(
        schema_version="1",
        batch_id="uart-status-001",
        meta={"author": "codex", "mode": "feature_batch"},
        goal="Add UART status reporting",
        batch_goal="Implement parser branch",
        allowed_files=["App/uart_cmd.c"],
        change_intent_by_file={"App/uart_cmd.c": "Add STATUS command parser branch"},
        acceptance_target={"type": "serial_pattern", "expect": "STATUS:OK"},
        constraints=["Do not modify vendor HAL"],
        risk_level="medium",
        stop_conditions=["If more files are needed, stop and expand contract"],
        inputs={"scenario": "freertos"},
        outputs={"expected_artifacts": ["review artifact", "run record"]},
    )

    assert contract.meta["author"] == "codex"
    assert contract.inputs["scenario"] == "freertos"
    assert contract.outputs["expected_artifacts"] == ["review artifact", "run record"]
