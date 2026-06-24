from embedded_ai_toolchain.release.formal_support_gate import FormalSupportGate


def test_formal_support_gate_requires_real_hardware_matrix_completion() -> None:
    gate = FormalSupportGate()
    result = gate.evaluate(
        hardware_results={
            "stm32f1_baremetal": True,
            "stm32f4_baremetal": True,
            "stm32f4_freertos": False,
            "stm32h7_freertos": False,
        }
    )

    assert result.release_ready is False
    assert "real hardware matrix incomplete" in result.reasons
