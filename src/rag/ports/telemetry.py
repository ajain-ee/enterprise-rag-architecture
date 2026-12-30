from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class TelemetryEvent:
    """One model call. Deliberately has no field for prompt, input or answer text."""

    ts: str
    stage: str
    model: str
    status: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    error: str | None = None


class TelemetrySink(ABC):
    @abstractmethod
    def emit(self, event: TelemetryEvent) -> None:
        """Record ``event``. Implementations must not raise on write failure."""
