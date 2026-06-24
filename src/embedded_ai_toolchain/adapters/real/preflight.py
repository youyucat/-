import shutil
from pathlib import Path


class FlashPreflight:
    def evaluate(
        self,
        *,
        target_id: str | None,
        board_cfg: str | None,
        flash_backend: str = "openocd",
    ) -> tuple[bool, str]:
        if not target_id:
            return False, "missing target identity"
        if flash_backend == "openocd" and not board_cfg:
            return False, "missing backend configuration"
        return True, "preflight ok"


_TOOL_ALIASES: dict[str, list[str]] = {
    "make": ["make"],
    "jlink": ["JLinkExe", "JLink.exe"],
    "stlink": ["st-flash", "st_flash.exe"],
    "openocd": ["openocd", "openocd.exe"],
    "arm_gcc": ["arm-none-eabi-gcc"],
}


def _tool_available(name: str, custom_path: str | None = None) -> bool:
    if custom_path:
        return Path(custom_path).exists()
    for alias in _TOOL_ALIASES.get(name, [name]):
        if shutil.which(alias) is not None:
            return True
    return False


class ToolchainPreflight:
    def evaluate(
        self,
        *,
        flash_backend: str = "openocd",
        firmware_elf: str | None = None,
        make_executable: str | None = None,
        jlink_executable: str | None = None,
        check_make: bool = True,
        check_flash: bool = True,
    ) -> tuple[bool, list[str]]:
        errors: list[str] = []

        if check_make and not _tool_available("make", make_executable):
            errors.append("make not found in PATH")

        if check_flash:
            if flash_backend == "jlink":
                if not _tool_available("jlink", jlink_executable):
                    errors.append("JLink not found (install SEGGER J-Link or set jlink_executable)")
            elif flash_backend == "stlink":
                if not _tool_available("stlink"):
                    errors.append("st-flash not found in PATH")
            else:
                if not _tool_available("openocd"):
                    errors.append("openocd not found in PATH")

        if check_flash and firmware_elf and not Path(firmware_elf).exists():
            errors.append(f"firmware not found: {firmware_elf}")

        if errors:
            return False, errors
        return True, []
