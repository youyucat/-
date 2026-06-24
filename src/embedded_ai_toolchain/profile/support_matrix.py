class SupportMatrix:
    def scenario_level(self, scenario: str) -> str:
        return "formal" if scenario in {"baremetal", "freertos"} else "unsupported"

    def chip_level(self, chip_name: str) -> str:
        if chip_name.startswith(("STM32F1", "STM32F4", "STM32H7")):
            return "formal"
        if chip_name:
            return "experimental"
        return "unsupported"
