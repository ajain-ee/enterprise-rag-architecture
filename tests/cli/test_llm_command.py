from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

import importlib

from rag.cli import app
from rag.ports import LLMClient, LLMError, LLMResult

llm_module = importlib.import_module("rag.cli.llm")
runner = CliRunner()


class FakeClient(LLMClient):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> LLMResult:
        self.prompts.append(prompt)
        if self.error:
            raise self.error
        return LLMResult(text="forty-two", model="fake", latency_ms=123.4)


def test_prints_answer_and_latency(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeClient()
    monkeypatch.setattr(llm_module, "_build_client", lambda config: fake)
    result = runner.invoke(app, ["llm", "meaning of life"])
    assert result.exit_code == 0
    assert "forty-two" in result.output
    assert "123 ms" in result.output
    assert fake.prompts == ["meaning of life"]


def test_custom_config_path_is_passed(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []

    def build(config: Path) -> LLMClient:
        seen.append(config)
        return FakeClient()

    monkeypatch.setattr(llm_module, "_build_client", build)
    runner.invoke(app, ["llm", "hi", "--config", "other.yaml"])
    assert seen == [Path("other.yaml")]


def test_llm_error_exits_one_without_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        llm_module, "_build_client", lambda config: FakeClient(LLMError("ollama is down"))
    )
    result = runner.invoke(app, ["llm", "hi"])
    assert result.exit_code == 1
    assert "ollama is down" in result.output
    assert "Traceback" not in result.output


def test_missing_config_exits_one(tmp_path: Path) -> None:
    result = runner.invoke(app, ["llm", "hi", "--config", str(tmp_path / "nope.yaml")])
    assert result.exit_code == 1
    assert "config file not found" in result.output
