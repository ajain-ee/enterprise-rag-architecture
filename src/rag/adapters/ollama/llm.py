from __future__ import annotations

import httpx

from rag.adapters.ollama._http import post_json
from rag.config import AppSettings
from rag.ports import LLMClient, LLMError, LLMResult


class OllamaLLMClient(LLMClient):
    def __init__(
        self,
        client: httpx.Client,
        base_url: str,
        model: str,
        timeout_seconds: float,
        think: bool = False,
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._think = think

    @classmethod
    def from_settings(cls, settings: AppSettings) -> OllamaLLMClient:
        client = httpx.Client(timeout=settings.ollama.timeout_seconds)
        return cls(
            client,
            settings.ollama.base_url,
            settings.llm.model,
            settings.ollama.timeout_seconds,
            settings.llm.think,
        )

    def generate(self, prompt: str) -> LLMResult:
        payload = {"model": self._model, "prompt": prompt, "stream": False, "think": self._think}
        body, latency_ms = post_json(
            self._client,
            self._base_url,
            "/api/generate",
            payload,
            model=self._model,
            timeout_seconds=self._timeout_seconds,
            error_cls=LLMError,
        )

        text = body.get("response")
        if not isinstance(text, str):
            raise LLMError("malformed response from Ollama: missing text 'response' field")

        return LLMResult(
            text=text,
            model=self._model,
            latency_ms=latency_ms,
            prompt_tokens=body.get("prompt_eval_count"),
            completion_tokens=body.get("eval_count"),
        )
