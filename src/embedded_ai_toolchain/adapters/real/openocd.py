class OpenOcdAdapter:
    def flash_command(self, board_cfg: str, firmware_elf: str) -> list[str]:
        return ["openocd", "-f", board_cfg, "-c", f"program {firmware_elf} verify reset exit"]