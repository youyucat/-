from pathlib import Path
import json
import shutil

from embedded_ai_toolchain.adapters.contract import AdapterContract, AdapterPlan
from embedded_ai_toolchain.adapters.real.bundle import resolve_build_backend
from embedded_ai_toolchain.adapters.real.keil_mdk import KeilMdkAdapter
from embedded_ai_toolchain.bootstrap.detector import ProjectDetector
from embedded_ai_toolchain.bootstrap.uvproj_parser import parse_uvprojx_metadata
from embedded_ai_toolchain.contracts.loop import LoopRequest
from embedded_ai_toolchain.contracts.verification import SerialOracle, VerificationContract
from embedded_ai_toolchain.contracts.variant_execution import VariantExecutionPlanResponse, VariantExecutionRequest


class VariantExecutionPlanner:
    def adapter_contract(self, *, build_backend: str, flash_backend: str) -> AdapterContract:
        return AdapterContract(
            plan=AdapterPlan(
                adapter_name=f"{build_backend}-{flash_backend}",
                doctor=["doctor"],
                inspect=["inspect"],
                build=["build"],
                flash=["flash"],
                verify=["verify"],
                dry_run_supported=True,
            )
        )

    def plan(self, request: VariantExecutionRequest) -> VariantExecutionPlanResponse:
        manifest, contract, execution_defaults = self._load_planning_context(request.variant_root)
        verification_contract = self._resolve_verification_contract(
            request=request,
            variant_root=request.variant_root,
            manifest=manifest,
            contract=contract,
        )
        runtime_inputs = self._normalize_runtime_inputs(self._merged_inputs(execution_defaults, request.runtime_inputs))
        serial_oracle = verification_contract.serial_oracle

        backend_hint = self._resolve_selected_backend(manifest, runtime_inputs)
        build_backend = self._resolve_build_backend(runtime_inputs)
        serial_port = self._string_or_none(runtime_inputs.get("serial_port")) or (
            serial_oracle.port if serial_oracle is not None else None
        )
        serial_baudrate = self._int_or_none(runtime_inputs.get("serial_baudrate")) or (
            serial_oracle.baudrate if serial_oracle is not None else None
        )
        verification_mode = str(
            runtime_inputs.get("verification_mode")
            or verification_contract.verification_mode
            or contract.get("verification_mode")
            or "serial+tcp"
        )
        required_inputs = {
            "makefile": runtime_inputs.get("makefile"),
            "firmware_elf": runtime_inputs.get("firmware_elf"),
            "serial_port": serial_port,
            "serial_baudrate": serial_baudrate,
        }
        if verification_mode == "serial+tcp":
            required_inputs["tcp_host"] = runtime_inputs.get("tcp_host")
            required_inputs["tcp_port"] = runtime_inputs.get("tcp_port")
        missing_inputs = [key for key, value in required_inputs.items() if value in (None, "")]
        serial_request = self._resolve_serial_request(
            runtime_inputs=runtime_inputs,
            runtime_overrides=request.runtime_inputs,
            verification_contract=verification_contract,
        )
        serial_expect = str(
            runtime_inputs.get("serial_expect")
            or verification_contract.serial_expect
            or (serial_oracle.expect if serial_oracle is not None else None)
            or contract.get("serial_expect")
            or "BOOT:OK"
        )
        tcp_expect = str(runtime_inputs.get("tcp_expect") or contract.get("tcp_expect") or "HEARTBEAT:OK")
        blocking_tools: list[str] = []
        if verification_mode not in {"serial+tcp", "serial"}:
            blocking_tools.append(f"unsupported verification_mode: {verification_mode}")

        if missing_inputs:
            return VariantExecutionPlanResponse(
                can_execute=False,
                backend_hint=backend_hint,
                missing_inputs=missing_inputs,
                missing_tools=blocking_tools,
                loop_request=None,
            )

        loop_request = LoopRequest(
            success=True,
            cold_start=request.cold_start,
            target_id=request.target_id,
            governance_mode=request.governance_mode,
            records_dir=request.records_dir,
            locks_dir=request.locks_dir,
            adapter_mode="real",
            execution_mode=request.execution_mode,
            approval_granted=request.approval_granted,
            requested_real_stages=list(request.requested_real_stages),
            stage_approvals=dict(request.stage_approvals),
            runner_backend=request.runner_backend,
            flash_backend=backend_hint or "openocd",
            build_backend=build_backend,
            make_executable=str(runtime_inputs["make_executable"]) if runtime_inputs.get("make_executable") not in (None, "") else None,
            jlink_executable=str(runtime_inputs["jlink_executable"]) if runtime_inputs.get("jlink_executable") not in (None, "") else None,
            jlink_device=self._resolve_jlink_device(manifest, runtime_inputs),
            makefile=str(self._resolve_variant_path(request.variant_root, runtime_inputs["makefile"])),
            board_cfg=self._board_cfg_for_backend(backend_hint, runtime_inputs, request.variant_root),
            firmware_elf=str(self._resolve_variant_path(request.variant_root, runtime_inputs["firmware_elf"])),
            serial_port=str(serial_port),
            serial_baudrate=int(serial_baudrate),
            serial_request=serial_request,
            serial_expect=serial_expect,
            tcp_host=str(runtime_inputs["tcp_host"]) if runtime_inputs.get("tcp_host") not in (None, "") else "",
            tcp_port=int(runtime_inputs["tcp_port"]) if runtime_inputs.get("tcp_port") not in (None, "") else 0,
            tcp_expect=tcp_expect,
        )
        missing_tools = self._missing_tools(
            backend_hint,
            build_backend,
            verification_mode,
            firmware_path=str(self._resolve_variant_path(request.variant_root, runtime_inputs["firmware_elf"])),
            make_executable=str(runtime_inputs["make_executable"]) if runtime_inputs.get("make_executable") not in (None, "") else None,
            jlink_executable=str(runtime_inputs["jlink_executable"]) if runtime_inputs.get("jlink_executable") not in (None, "") else None,
        )
        return VariantExecutionPlanResponse(
            can_execute=not (missing_tools or blocking_tools),
            backend_hint=backend_hint,
            missing_inputs=[],
            missing_tools=blocking_tools + missing_tools,
            loop_request=loop_request,
            verification_contract=verification_contract,
        )

    def _resolve_verification_contract(
        self,
        *,
        request: VariantExecutionRequest,
        variant_root: Path,
        manifest: dict[str, object],
        contract: dict[str, object],
    ) -> VerificationContract:
        if request.verification_contract is not None:
            return request.verification_contract
        feature_contract = self._verification_contract_from_feature_context(
            variant_root=variant_root,
            manifest=manifest,
        )
        if feature_contract is not None:
            return feature_contract
        return VerificationContract.model_validate(contract)

    def _verification_contract_from_feature_context(
        self,
        *,
        variant_root: Path,
        manifest: dict[str, object],
    ) -> VerificationContract | None:
        for candidate_root in self._feature_context_roots(variant_root=variant_root, manifest=manifest):
            context_path = candidate_root / ".embedded_ai" / "context" / "feature-current.json"
            if not context_path.exists():
                continue
            feature_context = self._read_json(context_path)
            confirmed_facts = dict(feature_context.get("confirmed_facts") or {})
            suggested = dict(confirmed_facts.get("suggested_acceptance_target") or {})
            if not suggested:
                continue
            serial_port = self._string_or_none(confirmed_facts.get("serial_port"))
            serial_expect = self._string_or_none(confirmed_facts.get("serial_expect"))
            serial_request = self._string_or_none(confirmed_facts.get("serial_request"))
            serial_baudrate = self._int_or_none(confirmed_facts.get("serial_baudrate")) or 115200
            target_type = str(suggested.get("type") or "").lower()
            if target_type == "serial_pattern" and serial_expect is not None and serial_port is not None:
                return VerificationContract(
                    verification_mode="serial",
                    serial_oracle=SerialOracle(
                        port=serial_port,
                        baudrate=serial_baudrate,
                        expect=serial_expect,
                    ),
                )
            if (
                target_type == "serial_request_response"
                and serial_expect is not None
                and serial_request is not None
                and serial_port is not None
            ):
                return VerificationContract(
                    verification_mode="serial",
                    serial_oracle=SerialOracle(
                        port=serial_port,
                        baudrate=serial_baudrate,
                        request=serial_request,
                        expect=serial_expect,
                    ),
                )
        return None

    @staticmethod
    def _feature_context_roots(variant_root: Path, manifest: dict[str, object]) -> list[Path]:
        roots: list[Path] = [variant_root]
        source_project = manifest.get("source_project")
        if source_project not in (None, ""):
            source_root = Path(str(source_project))
            if source_root not in roots:
                roots.append(source_root)
        return roots

    @staticmethod
    def _read_json(path: Path) -> dict[str, object]:
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _read_optional_json(path: Path) -> dict[str, object]:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def _load_planning_context(self, variant_root: Path) -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
        manifest_path = variant_root / "manifests" / "variant_manifest.json"
        contract_path = variant_root / "contracts" / "tcp_bridge_contract.json"
        execution_plan_path = variant_root / "manifests" / "execution_plan.json"
        if manifest_path.exists() and contract_path.exists():
            return (
                self._read_json(manifest_path),
                self._read_json(contract_path),
                self._read_optional_json(execution_plan_path),
            )
        return self._derive_direct_project_context(variant_root)

    def _derive_direct_project_context(
        self,
        project_root: Path,
    ) -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
        detection = ProjectDetector().detect(project_root)
        if detection.project_family != "cubemx_keil":
            raise FileNotFoundError(project_root / "manifests" / "variant_manifest.json")

        uvprojx_files = list(project_root.rglob("*.uvprojx"))
        ioc_files = list(project_root.glob("*.ioc"))
        ioc_file = ProjectDetector()._select_ioc_file(ioc_files, uvprojx_files)
        uvprojx = ProjectDetector()._select_uvprojx_for_ioc(ioc_file, uvprojx_files) if ioc_file is not None else None
        if uvprojx is None:
            raise FileNotFoundError(project_root / "manifests" / "variant_manifest.json")

        uvproj_meta = parse_uvprojx_metadata(uvprojx)
        artifact = self._direct_keil_artifact(project_root, uvprojx, uvproj_meta)
        manifest = {
            "source_project": str(project_root),
            "project_family": detection.project_family,
            "scenario": detection.scenario,
            "chip_name": detection.chip_name,
            "chip_part_number": detection.chip_part_number,
            "backend": "keil_openocd",
            "mutation_policy": "read_only_source",
            "bootstrap_mode": "direct_project_execution",
        }
        contract = self._direct_project_contract(project_root, detection.scenario)
        execution_defaults = {
            "build_backend": "keil-mdk",
            "uvprojx": str(uvprojx),
            "firmware_elf": str(artifact),
            "serial_port": None,
            "serial_baudrate": 115200,
            "verification_mode": str(contract["verification_mode"]),
        }
        if "tcp_expect" in contract:
            execution_defaults["tcp_host"] = "127.0.0.1"
            execution_defaults["tcp_port"] = 9000
        return manifest, contract, execution_defaults

    @staticmethod
    def _direct_keil_artifact(project_root: Path, uvprojx: Path, metadata: dict[str, str | bool | None]) -> Path:
        output_directory = str(metadata.get("output_directory") or "").replace("\\", "/").strip("/")
        output_name = str(metadata.get("output_name") or uvprojx.stem)
        create_hex = metadata.get("create_hex_file") is True
        artifact_dir = uvprojx.parent
        if output_directory:
            artifact_dir = artifact_dir / Path(output_directory)
        suffix = ".hex" if create_hex else ".axf"
        return artifact_dir / f"{output_name}{suffix}"

    @staticmethod
    def _direct_project_contract(project_root: Path, scenario: str) -> dict[str, object]:
        if scenario == "freertos":
            return {
                "verification_mode": "serial",
                "serial_expect": VariantExecutionPlanner._freertos_log_expect(project_root) or "this is log task",
            }
        return {
            "verification_mode": "serial+tcp",
            "serial_expect": "BOOT:OK",
            "tcp_expect": "HEARTBEAT:OK",
        }

    @staticmethod
    def _freertos_log_expect(project_root: Path) -> str | None:
        freertos_source = project_root / "Core" / "Src" / "freertos.c"
        if not freertos_source.exists():
            return None
        try:
            text = freertos_source.read_text(encoding="utf-8")
        except OSError:
            return None
        marker = 'printf("'
        start = text.find(marker)
        if start < 0:
            return None
        start += len(marker)
        end = text.find("\\r\\n", start)
        if end < 0:
            end = text.find('"', start)
        if end < 0:
            return None
        return text[start:end]

    @staticmethod
    def _merged_inputs(defaults: dict[str, object], overrides: dict[str, object]) -> dict[str, object]:
        merged = dict(defaults)
        merged.update(overrides)
        return merged

    @staticmethod
    def _normalize_runtime_inputs(runtime_inputs: dict[str, object]) -> dict[str, object]:
        normalized = dict(runtime_inputs)
        if VariantExecutionPlanner._resolve_build_backend(normalized) == "keil-mdk":
            if normalized.get("makefile") in (None, "") and normalized.get("uvprojx") not in (None, ""):
                normalized["makefile"] = normalized["uvprojx"]
            if normalized.get("make_executable") in (None, "") and normalized.get("uv4_executable") not in (None, ""):
                normalized["make_executable"] = normalized["uv4_executable"]
            if normalized.get("firmware_elf") in (None, ""):
                artifact = KeilMdkAdapter().select_flash_artifact(
                    {
                        "hex": VariantExecutionPlanner._string_or_none(normalized.get("firmware_hex")),
                        "bin": VariantExecutionPlanner._string_or_none(normalized.get("firmware_bin")),
                        "axf": VariantExecutionPlanner._string_or_none(normalized.get("firmware_axf")),
                        "elf": VariantExecutionPlanner._string_or_none(normalized.get("firmware_elf")),
                    }
                )
                if artifact:
                    normalized["firmware_elf"] = artifact
        return normalized

    @staticmethod
    def _resolve_variant_path(variant_root: Path, value: object) -> Path:
        path = Path(str(value))
        if path.is_absolute():
            return path
        return variant_root / path

    @staticmethod
    def _string_or_none(value: object) -> str | None:
        if value in (None, ""):
            return None
        return str(value)

    @staticmethod
    def _int_or_none(value: object) -> int | None:
        if value in (None, ""):
            return None
        return int(value)

    @staticmethod
    def _resolve_serial_request(
        runtime_inputs: dict[str, object],
        runtime_overrides: dict[str, object],
        verification_contract: VerificationContract,
    ) -> str | None:
        if "serial_request" in runtime_overrides:
            return VariantExecutionPlanner._string_or_none(runtime_overrides.get("serial_request"))

        serial_request = VariantExecutionPlanner._string_or_none(runtime_inputs.get("serial_request"))
        if serial_request is not None:
            return serial_request
        if verification_contract.serial_request is not None:
            return verification_contract.serial_request
        if verification_contract.serial_oracle is not None:
            return verification_contract.serial_oracle.request
        return None

    @staticmethod
    def _resolve_backend_hint(backend: str) -> str | None:
        normalized = backend.lower()
        if "jlink" in normalized:
            return "jlink"
        if "stlink" in normalized or "st-link" in normalized:
            return "stlink"
        if "openocd" in normalized or "arm_gcc_openocd" in normalized:
            return "openocd"
        return None

    @staticmethod
    def _resolve_build_backend(runtime_inputs: dict[str, object]) -> str:
        value = runtime_inputs.get("build_backend")
        return resolve_build_backend(str(value) if value not in (None, "") else None)

    @staticmethod
    def _resolve_selected_backend(manifest: dict[str, object], runtime_inputs: dict[str, object]) -> str | None:
        override = runtime_inputs.get("flash_backend")
        if override not in (None, ""):
            return VariantExecutionPlanner._resolve_backend_hint(str(override))
        return VariantExecutionPlanner._resolve_backend_hint(str(manifest.get("backend") or ""))

    @staticmethod
    def _resolve_jlink_device(manifest: dict[str, object], runtime_inputs: dict[str, object]) -> str | None:
        override = runtime_inputs.get("jlink_device")
        if override not in (None, ""):
            return str(override)
        chip_part_number = manifest.get("chip_part_number")
        if chip_part_number not in (None, ""):
            return str(chip_part_number)
        return None

    @staticmethod
    def _board_cfg_for_backend(
        backend_hint: str | None,
        runtime_inputs: dict[str, object],
        variant_root: Path,
    ) -> str | None:
        if backend_hint in {"jlink", "stlink"}:
            return None
        value = runtime_inputs.get("board_cfg")
        if value in (None, ""):
            return None
        return str(VariantExecutionPlanner._resolve_variant_path(variant_root, value))

    @staticmethod
    def _missing_tools(
        backend_hint: str | None,
        build_backend: str,
        verification_mode: str,
        firmware_path: str | None = None,
        make_executable: str | None = None,
        jlink_executable: str | None = None,
    ) -> list[str]:
        firmware_exists = bool(firmware_path) and Path(str(firmware_path)).exists()
        if build_backend == "keil-mdk":
            required = [] if firmware_exists and make_executable in (None, "") else [("uv4", make_executable)]
        else:
            required = [("make", make_executable), ("arm-none-eabi-gcc", None)]
        if backend_hint == "jlink":
            required.append(("jlink", jlink_executable))
        elif backend_hint == "stlink":
            required.append(("stlink", None))
        else:
            required.append(("openocd", None))
        missing: list[str] = []
        for tool, custom_path in required:
            if not VariantExecutionPlanner._tool_available(tool, custom_path):
                missing.append({
                    "jlink": "JLinkExe",
                    "stlink": "st-flash",
                    "uv4": "UV4.exe",
                }.get(tool, tool))
        return missing

    @staticmethod
    def _tool_available(tool: str, custom_path: str | None = None) -> bool:
        if custom_path:
            return Path(custom_path).exists()

        aliases = {
            "make": ["make"],
            "arm-none-eabi-gcc": ["arm-none-eabi-gcc"],
            "openocd": ["openocd", "openocd.exe"],
            "jlink": ["JLinkExe", "JLink.exe"],
            "stlink": ["st-flash", "st_flash.exe"],
            "uv4": ["UV4", "UV4.exe"],
        }.get(tool, [tool])

        for alias in aliases:
            if shutil.which(alias) is not None:
                return True
        return False
