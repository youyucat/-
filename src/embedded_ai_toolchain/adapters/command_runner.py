import subprocess


class CommandRunner:
    def __init__(self, executor=None) -> None:
        self.executor = executor
        self.records: list[dict[str, object]] = []

    def run(self, command: list[str]) -> subprocess.CompletedProcess[str]:
        if self.executor is not None:
            result = self.executor(command)
        else:
            try:
                result = subprocess.run(command, check=False, text=True, capture_output=True)
            except FileNotFoundError as exc:
                cmd_name = command[0] if command else "<unknown>"
                result = subprocess.CompletedProcess(
                    command, returncode=-1, stdout="", stderr=f"tool not found: {cmd_name}: {exc}",
                )
            except PermissionError as exc:
                result = subprocess.CompletedProcess(
                    command, returncode=-2, stdout="", stderr=str(exc),
                )
            except OSError as exc:
                result = subprocess.CompletedProcess(
                    command, returncode=-3, stdout="", stderr=str(exc),
                )
        self.records.append(
            {
                "command": list(command),
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        )
        return result

    def execution_trace(self) -> list[dict[str, object]]:
        return list(self.records)


class RecordingCommandRunner(CommandRunner):
    def __init__(self) -> None:
        super().__init__(executor=self._record)

    def _record(self, command: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
