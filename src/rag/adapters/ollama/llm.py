from __future__ import annotations

import time

import httpx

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
        url = f"{self._base_url}/api/generate"
        payload = {"model": self._model, "prompt": prompt, "stream": False, "think": self._think}

        start = time.perf_counter()
        try:
            response = self._client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMError(
                f"request to {self._base_url} timed out after "
                f"{self._timeout_seconds}s; raise ollama.timeout_seconds in config.yaml"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMError(
                f"cannot reach Ollama at {self._base_url}: {exc}. Is `ollama serve` running?"
            ) from exc
        latency_ms = (time.perf_counter() - start) * 1000

        if response.status_code == 404:
            raise LLMError(
                f"model '{self._model}' not found; run `ollama pull {self._model}`"
            )
        if not response.is_success:
            raise LLMError(
                f"Ollama returned HTTP {response.status_code}: {response.text[:200]}"
            )

        try:
            body = response.json()
            text = body["response"]
        except (ValueError, KeyError, TypeError) as exc:
            raise LLMError("malformed response from Ollama: missing 'response' field") from exc
        if not isinstance(text, str):
            raise LLMError("malformed response from Ollama: 'response' is not text")

        return LLMResult(
            text=text,
            model=self._model,
            latency_ms=latency_ms,
            prompt_tokens=body.get("prompt_eval_count"),
            completion_tokens=body.get("eval_count"),
        )
