from __future__ import annotations

import importlib

import pytest
from typer.testing import CliRunner

from rag.cli import app
from rag.core.doctor import CheckResult, Status

doctor_module = importlib.import_module("rag.cli.doctor")
runner = CliRunner()


def _patch(monkeypatch: pytest.MonkeyPatch, results: list[CheckResult]) -> None:
    monkeypatch.setattr(doctor_module, "run_checks", lambda *a, **k: results)


def test_all_ok_exits_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, [CheckResult("config", Status.OK, "valid")])
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "✓ config: valid" in result.output


def test_failure_shows_fix_and_exits_one(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(
        monkeypatch,
        [
            CheckResult("chat model", Status.FAIL, "x is not installed", "ollama pull x"),
            CheckResult("embedding model", Status.SKIPPED, "needs Ollama"),
        ],
    )
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "✗ chat model: x is not installed" in result.output
    assert "fix: ollama pull x" in result.output
    assert "- embedding model: needs Ollama" in result.output


def test_skipped_alone_exits_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, [CheckResult("ollama", Status.SKIPPED, "n/a")])
    assert runner.invoke(app, ["doctor"]).exit_code == 0


def test_help_lists_doctor() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "doctor" in result.output


def test_unknown_command_fails() -> None:
    assert runner.invoke(app, ["nonexistent"]).exit_code != 0
