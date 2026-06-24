class HardwareAcceptanceMatrix:
    def formal_targets(self) -> list[str]:
        return [
            "stm32f1_baremetal",
            "stm32f4_baremetal",
            "stm32f4_freertos",
            "stm32h7_freertos",
        ]

    def infer_formal_target(
        self,
        *,
        project_family: str,
        chip_part_number: str | None,
        chip_name: str | None,
        scenario: str,
    ) -> str | None:
        if project_family not in {"cubemx_keil", "cubemx_arm_gcc"}:
            return None
        identity = (chip_part_number or chip_name or "").upper()
        if identity.startswith("STM32F103"):
            return "stm32f1_baremetal" if scenario == "baremetal" else None
        if identity.startswith("STM32F4"):
            return "stm32f4_freertos" if scenario == "freertos" else "stm32f4_baremetal"
        if identity.startswith("STM32H7"):
            return "stm32h7_freertos" if scenario == "freertos" else None
        return None
