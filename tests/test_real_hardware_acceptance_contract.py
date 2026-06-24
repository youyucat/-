from embedded_ai_toolchain.release.hardware_acceptance import HardwareAcceptanceMatrix


def test_hardware_acceptance_matrix_declares_all_formal_v1_targets() -> None:
    matrix = HardwareAcceptanceMatrix().formal_targets()

    assert matrix == [
        "stm32f1_baremetal",
        "stm32f4_baremetal",
        "stm32f4_freertos",
        "stm32h7_freertos",
    ]
