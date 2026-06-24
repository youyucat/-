import subprocess
from pathlib import Path


class JLinkAdapter:
    def flash_command(
        self,
        firmware_elf: str,
        *,
        jlink_executable: str = "JLinkExe",
        device: str | None = None,
        interface: str | None = "SWD",
        speed_khz: int | None = 1000,
    ) -> list[str]:
        script_path = self.generate_script(
            firmware_elf,
            device=device,
            interface=interface,
            speed_khz=speed_khz,
        )
        command: list[str] = [jlink_executable, "-CommandFile", str(script_path)]
        if device is not None:
            command.extend(["-device", device])
        if interface is not None:
            command.extend(["-if", interface])
        if speed_khz is not None:
            command.extend(["-speed", str(speed_khz)])
        return command

    def flash_execute(
        self,
        firmware_elf: str,
        *,
        jlink_executable: str = "JLinkExe",
        device: str | None = None,
        interface: str | None = "SWD",
        speed_khz: int | None = 1000,
        timeout: float = 30.0,
    ) -> subprocess.CompletedProcess[str]:
        script_path = self.generate_script(
            firmware_elf,
            device=device,
            interface=interface,
            speed_khz=speed_khz,
        )
        command: list[str] = [jlink_executable, "-CommandFile", str(script_path)]
        if device is not None:
            command.extend(["-device", device])
        if interface is not None:
            command.extend(["-if", interface])
        if speed_khz is not None:
            command.extend(["-speed", str(speed_khz)])

        try:
            return subprocess.run(
                command,
                text=True,
                capture_output=True,
                timeout=timeout,
            )
        except FileNotFoundError:
            cmd_name = command[0] if command else "<unknown>"
            return subprocess.CompletedProcess(
                command, returncode=-1, stdout="", stderr=f"tool not found: {cmd_name}",
            )
        except OSError as exc:
            return subprocess.CompletedProcess(
                command, returncode=-3, stdout="", stderr=str(exc),
            )
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(
                command,
                returncode=-4,
                stdout="",
                stderr=f"jlink timeout after {timeout}s",
            )

    @staticmethod
    def generate_script(
        firmware_elf: str,
        *,
        device: str | None = None,
        interface: str | None = "SWD",
        speed_khz: int | None = 1000,
    ) -> Path:
        elf_path = Path(firmware_elf).resolve()
        script_path = elf_path.parent / "flash.jlink"
        interface_name = (interface or "SWD").upper()
        lines: list[str] = []
        if device is not None:
            lines.append(f"device {device}")
        lines.append(f"si {interface_name}")
        lines.append(f"speed {speed_khz or 4000}")
        lines.append("RSetType 0")
        lines.append("connect")
        lines.append("r")
        lines.append(f"loadfile {elf_path}")
        lines.append("r")
        lines.append("g")
        lines.append("exit")
        script_path.write_text("\n".join(lines) + "\n", encoding="ascii")
        return script_path
