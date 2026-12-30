from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from rag.cli import app
from rag.ports import Embedder, EmbedderError, EmbeddingResult, LLMClient, LLMResult
from rag.telemetry import jsonl

llm_module = importlib.import_module("rag.cli.llm")
embed_module = importlib.import_module("rag.cli.embed")
runner = CliRunner()

VALID = """\
ollama:
  base_url: http://localhost:11434
  timeout_seconds: 30
llm:
  model: cfg-llm
embedder:
  model: cfg-embed
"""


class OkLLM(LLMClient):
    def generate(self, prompt: str) -> LLMResult:
        return LLMResult("the answer", "cfg-llm", 40.0, 2, 3)

    @classmethod
    def from_settings(cls, settings: object) -> OkLLM:
        return cls()


class FailingEmbedder(Embedder):
    def embed(self, texts: list[str]) -> EmbeddingResult:
        raise EmbedderError("ollama down")

    @classmethod
    def from_settings(cls, settings: object) -> FailingEmbedder:
        return cls()


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    config = tmp_path / "config.yaml"
    config.write_text(VALID)
    calls = tmp_path / "results" / "calls.jsonl"
    monkeypatch.setattr(jsonl, "CALLS_PATH", calls)
    return config, calls


def test_llm_command_logs_one_ok_line(
    setup: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    config, calls = setup
    monkeypatch.setattr(llm_module, "OllamaLLMClient", OkLLM)
    result = runner.invoke(app, ["llm", "my secret prompt", "--config", str(config)])
    assert result.exit_code == 0
    (line,) = calls.read_text().splitlines()
    event = json.loads(line)
    assert (event["stage"], event["status"], event["model"]) == ("llm", "ok", "cfg-llm")
    assert event["latency_ms"] == 40.0
    assert "secret" not in line
    assert "the answer" not in line


def test_embed_command_failure_logs_error_line(
    setup: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    config, calls = setup
    monkeypatch.setattr(embed_module, "OllamaEmbedder", FailingEmbedder)
    result = runner.invoke(app, ["embed", "private text", "--config", str(config)])
    assert result.exit_code == 1
    (line,) = calls.read_text().splitlines()
    event = json.loads(line)
    assert (event["stage"], event["status"], event["error"]) == ("embed", "error", "EmbedderError")
    assert event["model"] == "cfg-embed"
    assert "private" not in line
