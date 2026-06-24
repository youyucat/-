class ArmGccAdapter:
    def build_command(self, makefile: str, make_executable: str = "make") -> list[str]:
        return [make_executable, "-f", makefile]
