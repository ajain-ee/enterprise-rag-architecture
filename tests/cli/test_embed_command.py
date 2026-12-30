from __future__ import annotations

import importlib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from rag.cli import app
from rag.ports import Embedder, EmbedderError, EmbeddingResult

embed_module = importlib.import_module("rag.cli.embed")
runner = CliRunner()


class FakeEmbedder(Embedder):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.texts: list[list[str]] = []

    def embed(self, texts: list[str]) -> EmbeddingResult:
        self.texts.append(texts)
        if self.error:
            raise self.error
        return EmbeddingResult(vectors=[[0.5] * 1024], model="fake", latency_ms=12.0)


def test_prints_dimension(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeEmbedder()
    monkeypatch.setattr(embed_module, "_build_embedder", lambda config: fake)
    result = runner.invoke(app, ["embed", "hello"])
    assert result.exit_code == 0
    assert "dimension: 1024" in result.output
    assert "model: fake" in result.output
    assert fake.texts == [["hello"]]


def test_custom_config_path(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []

    def build(config: Path) -> Embedder:
        seen.append(config)
        return FakeEmbedder()

    monkeypatch.setattr(embed_module, "_build_embedder", build)
    runner.invoke(app, ["embed", "hi", "--config", "other.yaml"])
    assert seen == [Path("other.yaml")]


def test_embedder_error_exits_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        embed_module, "_build_embedder", lambda config: FakeEmbedder(EmbedderError("down"))
    )
    result = runner.invoke(app, ["embed", "hi"])
    assert result.exit_code == 1
    assert "down" in result.output
    assert "Traceback" not in result.output


def test_missing_config_exits_one(tmp_path: Path) -> None:
    result = runner.invoke(app, ["embed", "hi", "--config", str(tmp_path / "nope.yaml")])
    assert result.exit_code == 1
    assert "config file not found" in result.output
