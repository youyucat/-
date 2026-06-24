import sys


class SerialCaptureAdapter:
    def __init__(self, python_executable: str | None = None) -> None:
        self.python = python_executable or sys.executable

    def capture_command(
        self,
        port: str,
        baudrate: int,
        timeout: float = 3.0,
        request: str | None = None,
        expect: str | None = None,
    ) -> list[str]:
        command = [
            self.python, "-m", "embedded_ai_toolchain.tools.serial_capture",
            "--port", port,
            "--baudrate", str(baudrate),
            "--timeout", str(timeout),
        ]
        if request:
            command.extend(["--request", request])
        if expect:
            command.extend(["--expect", expect])
        return command
