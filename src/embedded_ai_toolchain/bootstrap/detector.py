from pathlib import Path

from embedded_ai_toolchain.contracts.bootstrap import BootstrapDetectionResult
from embedded_ai_toolchain.bootstrap.uvproj_parser import parse_uvprojx_device


class ProjectDetector:
    def detect(self, project_root: Path) -> BootstrapDetectionResult:
        ioc_files = list(project_root.glob("*.ioc"))
        uvprojx_files = list(project_root.rglob("*.uvprojx"))
        makefiles = list(project_root.rglob("Makefile"))
        discovered = [str(path.relative_to(project_root)) for path in [*ioc_files, *uvprojx_files, *makefiles]]

        if uvprojx_files and ioc_files:
            ioc_file = self._select_ioc_file(ioc_files, uvprojx_files)
            if ioc_file is None:
                return BootstrapDetectionResult(project_family="unknown", discovered_files=discovered)
            scenario, chip_name, chip_part_number, package, flash_kb, ram_kb, clock_source, enabled_peripherals, uart_candidate = self._parse_ioc(ioc_file)
            selected_uvprojx = self._select_uvprojx_for_ioc(ioc_file, uvprojx_files)
            project_device = parse_uvprojx_device(selected_uvprojx) if selected_uvprojx is not None else None
            return BootstrapDetectionResult(
                project_family="cubemx_keil",
                scenario=scenario,
                chip_name=chip_name,
                chip_part_number=chip_part_number,
                project_device=project_device,
                package=package,
                flash_kb=flash_kb,
                ram_kb=ram_kb,
                clock_source=clock_source,
                enabled_peripherals=enabled_peripherals,
                build_backend="keil-mdk",
                flash_backend_candidates=["openocd", "jlink"],
                uart_candidate=uart_candidate,
                conflict_keys=self._conflict_keys(
                    chip_name=chip_name,
                    chip_part_number=chip_part_number,
                    project_device=project_device,
                ),
                discovered_files=discovered,
            )

        if makefiles and ioc_files:
            ioc_file = ioc_files[0] if len(ioc_files) == 1 else None
            if ioc_file is None:
                return BootstrapDetectionResult(project_family="unknown", discovered_files=discovered)
            scenario, chip_name, chip_part_number, package, flash_kb, ram_kb, clock_source, enabled_peripherals, uart_candidate = self._parse_ioc(ioc_file)
            return BootstrapDetectionResult(
                project_family="cubemx_arm_gcc",
                scenario=scenario,
                chip_name=chip_name,
                chip_part_number=chip_part_number,
                package=package,
                flash_kb=flash_kb,
                ram_kb=ram_kb,
                clock_source=clock_source,
                enabled_peripherals=enabled_peripherals,
                build_backend="arm-gcc",
                flash_backend_candidates=["openocd", "stlink", "jlink"],
                uart_candidate=uart_candidate,
                discovered_files=discovered,
            )

        return BootstrapDetectionResult(project_family="unknown", discovered_files=discovered)

    def _parse_ioc(
        self,
        path: Path,
    ) -> tuple[str, str | None, str | None, str | None, int | None, int | None, str | None, list[str], str | None]:
        lines = path.read_text(encoding="utf-8").splitlines()
        scenario = "freertos" if any("FREERTOS" in line.upper() for line in lines) else "baremetal"
        chip_name = next((line.split("=", 1)[1] for line in lines if line.startswith("Mcu.Name=")), None)
        chip_part_number = next((line.split("=", 1)[1] for line in lines if line.startswith("Mcu.CPN=")), None)
        package = next((line.split("=", 1)[1] for line in lines if line.startswith("Mcu.Package=")), None)
        clock_source = "hse" if any("HSE" in line for line in lines) else None
        uart_candidate = "usart1" if any("USART1" in line.upper() for line in lines) else None
        enabled_peripherals = ["usart1"] if uart_candidate else []
        flash_kb, ram_kb = self._memory_from_part_number(chip_part_number)
        return scenario, chip_name, chip_part_number, package, flash_kb, ram_kb, clock_source, enabled_peripherals, uart_candidate

    def _memory_from_part_number(self, chip_part_number: str | None) -> tuple[int | None, int | None]:
        if not chip_part_number:
            return None, None
        normalized = chip_part_number.upper()
        if normalized.startswith("STM32F103RC"):
            return 256, 48
        if normalized.startswith("STM32F103C8"):
            return 64, 20
        if normalized.startswith("STM32F411CE"):
            return 512, 128
        if normalized.startswith("STM32F411RE"):
            return 512, 128
        return None, None

    def _conflict_keys(
        self,
        *,
        chip_name: str | None,
        chip_part_number: str | None,
        project_device: str | None,
    ) -> list[str]:
        if not project_device:
            return []
        ioc_identities = [value for value in [chip_name, chip_part_number] if value]
        if not ioc_identities:
            return []
        for identity in ioc_identities:
            if self._identity_matches(project_device, identity):
                return []
        return ["chip_identity_conflict"]

    def _select_uvprojx_for_ioc(self, ioc_file: Path, uvprojx_files: list[Path]) -> Path | None:
        stem_matches = [path for path in uvprojx_files if path.stem.lower() == ioc_file.stem.lower()]
        if len(stem_matches) == 1:
            return stem_matches[0]
        if len(uvprojx_files) == 1:
            return uvprojx_files[0]
        return None

    def _select_ioc_file(self, ioc_files: list[Path], uvprojx_files: list[Path]) -> Path | None:
        if len(ioc_files) == 1:
            return ioc_files[0]
        uvprojx_stems = {path.stem.lower() for path in uvprojx_files}
        stem_matches = [path for path in ioc_files if path.stem.lower() in uvprojx_stems]
        if len(stem_matches) == 1:
            return stem_matches[0]
        return None

    def _identity_matches(self, project_device: str, identity: str) -> bool:
        normalized_device = self._normalize_identity(project_device)
        normalized_identity = self._normalize_identity(identity)
        min_length = min(len(normalized_device), len(normalized_identity))
        for index in range(min_length):
            left = normalized_device[index]
            right = normalized_identity[index]
            if left == right or left == "X" or right == "X":
                continue
            return False
        return True

    def _normalize_identity(self, value: str) -> str:
        return "".join(character for character in value.upper() if character.isalnum())
