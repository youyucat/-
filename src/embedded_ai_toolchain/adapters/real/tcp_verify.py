import sys


class TcpVerifyAdapter:
    def __init__(self, python_executable: str | None = None) -> None:
        self.python = python_executable or sys.executable

    def verify_command(
        self,
        host: str,
        port: int,
        timeout: float = 3.0,
        expect: str | None = None,
    ) -> list[str]:
        command = [
            self.python, "-m", "embedded_ai_toolchain.tools.tcp_verify",
            "--host", host,
            "--port", str(port),
            "--timeout", str(timeout),
        ]
        if expect:
            command.extend(["--expect", expect])
        return command
