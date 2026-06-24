class KeilMdkAdapter:
    def build_command(self, uvprojx: str, *, uv4_executable: str = "UV4.exe") -> list[str]:
        return [uv4_executable, "-b", uvprojx]

    def select_flash_artifact(self, artifacts: dict[str, str | None]) -> str | None:
        for key in ("hex", "bin", "axf", "elf"):
            value = artifacts.get(key)
            if value:
                return value
        return None
