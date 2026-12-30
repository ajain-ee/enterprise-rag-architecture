from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class LLMError(Exception):
    """Raised when an LLM provider call fails."""


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class LLMClient(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> LLMResult:
        """Return the model's answer to ``prompt``."""
