from __future__ import annotations

import httpx

from rag.adapters.ollama._http import post_json
from rag.config import AppSettings
from rag.ports import Embedder, EmbedderError, EmbeddingResult


class OllamaEmbedder(Embedder):
    def __init__(
        self,
        client: httpx.Client,
        base_url: str,
        model: str,
        timeout_seconds: float,
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_seconds = timeout_seconds

    @classmethod
    def from_settings(cls, settings: AppSettings) -> OllamaEmbedder:
        client = httpx.Client(timeout=settings.ollama.timeout_seconds)
        return cls(
            client,
            settings.ollama.base_url,
            settings.embedder.model,
            settings.ollama.timeout_seconds,
        )

    def embed(self, texts: list[str]) -> EmbeddingResult:
        if not texts:
            raise EmbedderError("embed() needs at least one text")

        body, latency_ms = post_json(
            self._client,
            self._base_url,
            "/api/embed",
            {"model": self._model, "input": texts},
            model=self._model,
            timeout_seconds=self._timeout_seconds,
            error_cls=EmbedderError,
        )

        vectors = body.get("embeddings")
        if not isinstance(vectors, list) or not all(
            isinstance(v, list) and v for v in vectors
        ):
            raise EmbedderError("malformed response from Ollama: missing 'embeddings'")
        if len(vectors) != len(texts):
            raise EmbedderError(
                f"Ollama returned {len(vectors)} vectors for {len(texts)} texts"
            )
        if len({len(v) for v in vectors}) != 1:
            raise EmbedderError("Ollama returned vectors of differing lengths")

        return EmbeddingResult(
            vectors=vectors,
            model=self._model,
            latency_ms=latency_ms,
            prompt_tokens=body.get("prompt_eval_count"),
        )
