class STLinkAdapter:
    def flash_command(self, firmware_elf: str) -> list[str]:
        return ["st-flash", "--reset", "write", firmware_elf, "0x08000000"]
