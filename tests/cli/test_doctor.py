from __future__ import annotations

from typer.testing import CliRunner

from rag.cli import app

runner = CliRunner()


def test_doctor_runs_and_exits_zero() -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "no checks implemented yet" in result.output


def test_help_lists_doctor() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "doctor" in result.output


def test_unknown_command_fails() -> None:
    result = runner.invoke(app, ["nonexistent"])
    assert result.exit_code != 0
