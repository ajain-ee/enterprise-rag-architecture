from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

from rag.ports import (
    Embedder,
    EmbeddingResult,
    LLMClient,
    LLMResult,
    TelemetryEvent,
    TelemetrySink,
)

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def _safe_emit(sink: TelemetrySink, event: TelemetryEvent) -> None:
    try:
        sink.emit(event)
    except Exception:  # noqa: BLE001 - telemetry must never break a model call
        logger.warning("telemetry sink failed", exc_info=True)


class InstrumentedLLMClient(LLMClient):
    def __init__(self, inner: LLMClient, sink: TelemetrySink, model: str = "unknown") -> None:
        self._inner = inner
        self._sink = sink
        self._model = model

    def generate(self, prompt: str) -> LLMResult:
        start = time.perf_counter()
        try:
            result = self._inner.generate(prompt)
        except Exception as exc:
            _safe_emit(
                self._sink,
                TelemetryEvent(
                    ts=_now(),
                    stage="llm",
                    model=self._model,
                    status="error",
                    latency_ms=(time.perf_counter() - start) * 1000,
                    error=type(exc).__name__,
                ),
            )
            raise
        _safe_emit(
            self._sink,
            TelemetryEvent(
                ts=_now(),
                stage="llm",
                model=result.model,
                status="ok",
                latency_ms=result.latency_ms,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
            ),
        )
        return result


class InstrumentedEmbedder(Embedder):
    def __init__(self, inner: Embedder, sink: TelemetrySink, model: str = "unknown") -> None:
        self._inner = inner
        self._sink = sink
        self._model = model

    def embed(self, texts: list[str]) -> EmbeddingResult:
        start = time.perf_counter()
        try:
            result = self._inner.embed(texts)
        except Exception as exc:
            _safe_emit(
                self._sink,
                TelemetryEvent(
                    ts=_now(),
                    stage="embed",
                    model=self._model,
                    status="error",
                    latency_ms=(time.perf_counter() - start) * 1000,
                    error=type(exc).__name__,
                ),
            )
            raise
        _safe_emit(
            self._sink,
            TelemetryEvent(
                ts=_now(),
                stage="embed",
                model=result.model,
                status="ok",
                latency_ms=result.latency_ms,
                prompt_tokens=result.prompt_tokens,
            ),
        )
        return result
