from pathlib import Path

from embedded_ai_toolchain.adapters.command_runner import CommandRunner
from embedded_ai_toolchain.adapters.base import AdapterBundle, StepResult
from embedded_ai_toolchain.adapters.contract import AdapterContract, AdapterPlan
from embedded_ai_toolchain.adapters.real.arm_gcc import ArmGccAdapter
from embedded_ai_toolchain.adapters.real.jlink import JLinkAdapter
from embedded_ai_toolchain.adapters.real.keil_mdk import KeilMdkAdapter
from embedded_ai_toolchain.adapters.real.openocd import OpenOcdAdapter
from embedded_ai_toolchain.adapters.real.preflight import FlashPreflight
from embedded_ai_toolchain.adapters.real.serial_capture import SerialCaptureAdapter
from embedded_ai_toolchain.adapters.real.stlink import STLinkAdapter
from embedded_ai_toolchain.adapters.real.tcp_verify import TcpVerifyAdapter


SUPPORTED_BUILD_BACKENDS = frozenset({"arm-gcc", "keil-mdk"})


def resolve_build_backend(build_backend: str | None) -> str:
    normalized = (build_backend or "").strip().lower()
    if not normalized:
        return "arm-gcc"
    if normalized in SUPPORTED_BUILD_BACKENDS:
        return normalized
    raise ValueError(f"Unsupported build_backend: {build_backend}")


class RealCommandAdapterBundle(AdapterBundle):
    def __init__(
        self,
        makefile: str,
        board_cfg: str,
        firmware_elf: str,
        serial_port: str,
        serial_baudrate: int,
        tcp_host: str,
        tcp_port: int,
        make_executable: str | None = None,
        build_backend: str | None = None,
        serial_request: str | None = None,
        serial_expect: str | None = None,
        tcp_expect: str | None = None,
        execution_mode: str = "dry_run",
        runner_backend: str = "recording",
        flash_backend: str = "openocd",
        stage_execution: dict[str, str] | None = None,
        command_runner: CommandRunner | None = None,
        jlink_executable: str | None = None,
        target_device: str | None = None,
    ) -> None:
        self.makefile = makefile.replace("\\", "/")
        self.board_cfg = board_cfg.replace("\\", "/")
        self.firmware_elf = firmware_elf.replace("\\", "/")
        self.make_executable = make_executable
        self.build_backend = resolve_build_backend(build_backend)
        self.serial_port = serial_port
        self.serial_baudrate = serial_baudrate
        self.serial_request = serial_request
        self.serial_expect = serial_expect
        self.tcp_host = tcp_host
        self.tcp_port = tcp_port
        self.tcp_expect = tcp_expect
        self.execution_mode = execution_mode
        self.runner_backend = runner_backend
        self.flash_backend = flash_backend
        self.jlink_executable = jlink_executable
        self.target_device = target_device
        self.stage_execution = stage_execution or {
            "build": "dry_run",
            "flash": "dry_run",
            "verify": "dry_run",
        }
        self.arm_gcc = ArmGccAdapter()
        self.keil_mdk = KeilMdkAdapter()
        self.openocd = OpenOcdAdapter()
        self.stlink = STLinkAdapter()
        self.jlink = JLinkAdapter()
        self.serial_capture = SerialCaptureAdapter()
        self.tcp_verify = TcpVerifyAdapter()
        self.preflight = FlashPreflight()
        self.command_runner = command_runner
        self.trace_records: list[dict[str, object]] = []
        self.error_summaries: dict[str, dict[str, object]] = {}

    def adapter_contract(self) -> AdapterContract:
        return AdapterContract(
            plan=AdapterPlan(
                adapter_name=f"{self.build_backend}-{self.flash_backend}",
                doctor=["doctor"],
                inspect=["inspect"],
                build=["build"],
                flash=["flash"],
                verify=["verify"],
                dry_run_supported=True,
            )
        )

    def _has_existing_keil_artifact(self) -> bool:
        return self.build_backend == "keil-mdk" and Path(self.firmware_elf).exists()

    def _serial_only_verify(self) -> bool:
        return self.tcp_host in {"", None} or self.tcp_port <= 0

    def _flash_command(self) -> list[str]:
        if self.flash_backend == "stlink":
            return self.stlink.flash_command(self.firmware_elf)
        if self.flash_backend == "jlink":
            kwargs: dict[str, object] = {}
            if self.jlink_executable:
                kwargs["jlink_executable"] = self.jlink_executable
            if self.target_device:
                kwargs["device"] = self.target_device
            return self.jlink.flash_command(self.firmware_elf, **kwargs)
        return self.openocd.flash_command(self.board_cfg, self.firmware_elf)

    def _build_command(self) -> list[str]:
        if self.build_backend == "keil-mdk":
            return self.keil_mdk.build_command(
                self.makefile,
                uv4_executable=self.make_executable or "UV4.exe",
            )
        return self.arm_gcc.build_command(
            self.makefile,
            make_executable=self.make_executable or "make",
        )

    def command_plan(self) -> dict[str, list[str]]:
        return {
            "build": self._build_command(),
            "flash": self._flash_command(),
            "verify_serial": self.serial_capture.capture_command(
                self.serial_port,
                self.serial_baudrate,
                request=self.serial_request,
                expect=self.serial_expect,
            ),
            "verify_tcp": self.tcp_verify.verify_command(
                self.tcp_host,
                self.tcp_port,
                expect=self.tcp_expect,
            ),
        }

    def establish_baseline(self) -> StepResult:
        return StepResult(True, "baseline ready")

    def review(self) -> StepResult:
        return StepResult(True, "review ok")

    def build(self) -> StepResult:
        if self._has_existing_keil_artifact() and self.make_executable is None:
            return StepResult(True, f"skip-build: existing artifact {self.firmware_elf}")
        command = self.command_plan()["build"]
        if self.execution_mode == "execute" and self.command_runner is not None and self.stage_execution.get("build") == "execute":
            result = self.command_runner.run(command)
            self.trace_records.append({"stage": "build", "command": list(command), "returncode": result.returncode})
            if result.returncode != 0:
                self.error_summaries["build"] = {
                    "command": list(command),
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                }
            return StepResult(result.returncode == 0, f"execute: {' '.join(command)}")
        return StepResult(True, f"dry-run: {' '.join(command)}")

    def flash(self) -> StepResult:
        command = self.command_plan()["flash"]
        if self.execution_mode == "execute" and self.stage_execution.get("flash") == "execute":
            if self.flash_backend == "jlink":
                kwargs: dict[str, object] = {}
                if self.jlink_executable:
                    kwargs["jlink_executable"] = self.jlink_executable
                if self.target_device:
                    kwargs["device"] = self.target_device
                result = self.jlink.flash_execute(self.firmware_elf, **kwargs)
            elif self.command_runner is not None:
                result = self.command_runner.run(command)
            else:
                return StepResult(True, f"dry-run: {' '.join(command)}")
            self.trace_records.append({"stage": "flash", "command": list(command), "returncode": result.returncode})
            if result.returncode != 0:
                self.error_summaries["flash"] = {
                    "command": list(command),
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                }
            return StepResult(result.returncode == 0, f"execute: {' '.join(command)}")
        return StepResult(True, f"dry-run: {' '.join(command)}")

    def verify(self) -> StepResult:
        plan = self.command_plan()
        serial_command = plan["verify_serial"]
        tcp_command = plan["verify_tcp"]
        if self.execution_mode == "execute" and self.command_runner is not None and self.stage_execution.get("verify") == "execute":
            if self._serial_only_verify():
                serial_attempts = []
                serial_result = None
                for _ in range(2):
                    serial_result = self.command_runner.run(serial_command)
                    serial_attempts.append(serial_result)
                    self.trace_records.append(
                        {"stage": "verify_serial", "command": list(serial_command), "returncode": serial_result.returncode}
                    )
                    if serial_result.returncode == 0:
                        break
                assert serial_result is not None
                ok = serial_result.returncode == 0
                if not ok:
                    detail = serial_result.stderr or serial_result.stdout or "serial verification failed"
                    attempt_records = [
                        {
                            "command": list(serial_command),
                            "returncode": attempt.returncode,
                            "stdout": attempt.stdout,
                            "stderr": attempt.stderr,
                        }
                        for attempt in serial_attempts
                    ]
                    if (
                        len(serial_attempts) >= 2
                        and all(attempt.returncode != 0 for attempt in serial_attempts)
                        and all(not str(attempt.stdout or "").strip() for attempt in serial_attempts)
                        and all("pattern not found" in str(attempt.stderr or "").lower() for attempt in serial_attempts)
                    ):
                        detail = f"no serial data captured before timeout after {len(serial_attempts)} attempts"
                    self.error_summaries["verify"] = {
                        "detail": detail,
                        "serial": {
                            "command": list(serial_command),
                            "returncode": serial_result.returncode,
                            "stdout": serial_result.stdout,
                            "stderr": serial_result.stderr,
                        },
                        "serial_attempts": attempt_records,
                    }
                return StepResult(ok, f"execute: {' '.join(serial_command)}")
            serial_result = self.command_runner.run(serial_command)
            self.trace_records.append({"stage": "verify_serial", "command": list(serial_command), "returncode": serial_result.returncode})
            tcp_result = self.command_runner.run(tcp_command)
            self.trace_records.append({"stage": "verify_tcp", "command": list(tcp_command), "returncode": tcp_result.returncode})
            ok = serial_result.returncode == 0 and tcp_result.returncode == 0
            if not ok:
                detail = (
                    serial_result.stderr
                    or tcp_result.stderr
                    or serial_result.stdout
                    or tcp_result.stdout
                    or "verification failed"
                )
                self.error_summaries["verify"] = {
                    "detail": detail,
                    "serial": {
                        "command": list(serial_command),
                        "returncode": serial_result.returncode,
                        "stdout": serial_result.stdout,
                        "stderr": serial_result.stderr,
                    },
                    "tcp": {
                        "command": list(tcp_command),
                        "returncode": tcp_result.returncode,
                        "stdout": tcp_result.stdout,
                        "stderr": tcp_result.stderr,
                    },
                }
            return StepResult(ok, f"execute: {' '.join(serial_command)} | {' '.join(tcp_command)}")
        if self._serial_only_verify():
            return StepResult(True, f"dry-run: {' '.join(serial_command)}")
        return StepResult(True, f"dry-run: {' '.join(serial_command)} | {' '.join(tcp_command)}")

    def execution_trace(self) -> list[dict[str, object]]:
        return list(self.trace_records)

    def error_summary(self) -> dict[str, dict[str, object]]:
        return dict(self.error_summaries)

    def execution_policy(self) -> dict[str, str]:
        return dict(self.stage_execution)
