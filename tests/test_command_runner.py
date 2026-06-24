from embedded_ai_toolchain.adapters.command_runner import CommandRunner


def test_command_runner_returns_error_on_missing_executable() -> None:
    runner = CommandRunner()
    result = runner.run(["nonexistent_tool_xyz", "--help"])

    assert result.returncode == -1
    assert "tool not found" in result.stderr
    assert len(runner.records) == 1
    assert runner.records[0]["returncode"] == -1


def test_command_runner_records_successful_execution() -> None:
    runner = CommandRunner()
    result = runner.run(["python", "--version"])

    assert result.returncode == 0
    assert len(runner.records) == 1
