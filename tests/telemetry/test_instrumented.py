from __future__ import annotations

import pytest

from rag.ports import (
    Embedder,
    EmbedderError,
    EmbeddingResult,
    LLMClient,
    LLMError,
    LLMResult,
    TelemetryEvent,
    TelemetrySink,
)
from rag.telemetry import InstrumentedEmbedder, InstrumentedLLMClient


class ListSink(TelemetrySink):
    def __init__(self) -> None:
        self.events: list[TelemetryEvent] = []

    def emit(self, event: TelemetryEvent) -> None:
        self.events.append(event)


class BrokenSink(TelemetrySink):
    def emit(self, event: TelemetryEvent) -> None:
        raise RuntimeError("sink down")


class FakeLLM(LLMClient):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def generate(self, prompt: str) -> LLMResult:
        if self.error:
            raise self.error
        return LLMResult("secret answer", "qwen", 50.0, 7, 9)


class FakeEmbedder(Embedder):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def embed(self, texts: list[str]) -> EmbeddingResult:
        if self.error:
            raise self.error
        return EmbeddingResult([[0.1, 0.2]], "bge", 20.0, 5)


def test_llm_ok_event() -> None:
    sink = ListSink()
    result = InstrumentedLLMClient(FakeLLM(), sink, "cfg-model").generate("secret prompt")
    assert result.text == "secret answer"
    (event,) = sink.events
    assert (event.stage, event.status, event.model) == ("llm", "ok", "qwen")
    assert event.latency_ms == 50.0
    assert (event.prompt_tokens, event.completion_tokens) == (7, 9)
    assert event.error is None
    dumped = repr(event)
    assert "secret" not in dumped


def test_llm_error_event_and_reraise() -> None:
    sink = ListSink()
    wrapped = InstrumentedLLMClient(FakeLLM(LLMError("boom detail")), sink, "cfg-model")
    with pytest.raises(LLMError, match="boom detail"):
        wrapped.generate("p")
    (event,) = sink.events
    assert (event.stage, event.status, event.model) == ("llm", "error", "cfg-model")
    assert event.error == "LLMError"
    assert event.latency_ms >= 0
    assert "boom detail" not in repr(event)


def test_llm_sink_failure_does_not_affect_result() -> None:
    result = InstrumentedLLMClient(FakeLLM(), BrokenSink()).generate("p")
    assert result.text == "secret answer"


def test_embed_ok_event() -> None:
    sink = ListSink()
    result = InstrumentedEmbedder(FakeEmbedder(), sink, "cfg").embed(["private text"])
    assert result.dimension == 2
    (event,) = sink.events
    assert (event.stage, event.status, event.model) == ("embed", "ok", "bge")
    assert event.prompt_tokens == 5
    assert "private" not in repr(event)


def test_embed_error_event_and_reraise() -> None:
    sink = ListSink()
    wrapped = InstrumentedEmbedder(FakeEmbedder(EmbedderError("x")), sink, "cfg")
    with pytest.raises(EmbedderError):
        wrapped.embed(["t"])
    (event,) = sink.events
    assert (event.stage, event.status, event.error) == ("embed", "error", "EmbedderError")


def test_embed_sink_failure_does_not_affect_result() -> None:
    assert InstrumentedEmbedder(FakeEmbedder(), BrokenSink()).embed(["t"]).dimension == 2
