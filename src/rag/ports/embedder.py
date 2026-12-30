from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class EmbedderError(Exception):
    """Raised when an embedding provider call fails."""


@dataclass(frozen=True)
class EmbeddingResult:
    vectors: list[list[float]]
    model: str
    latency_ms: float
    prompt_tokens: int | None = None

    @property
    def dimension(self) -> int:
        return len(self.vectors[0])


class Embedder(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> EmbeddingResult:
        """Return one vector per input text."""
