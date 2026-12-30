from __future__ import annotations

import httpx

from rag.adapters.ollama._http import get_json
from rag.config import AppSettings
from rag.ports import CatalogError, ModelCatalog


class OllamaModelCatalog(ModelCatalog):
    def __init__(self, client: httpx.Client, base_url: str, timeout_seconds: float) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    @classmethod
    def from_settings(cls, settings: AppSettings) -> OllamaModelCatalog:
        client = httpx.Client(timeout=settings.ollama.timeout_seconds)
        return cls(client, settings.ollama.base_url, settings.ollama.timeout_seconds)

    def list_models(self) -> list[str]:
        body, _ = get_json(
            self._client,
            self._base_url,
            "/api/tags",
            timeout_seconds=self._timeout_seconds,
            error_cls=CatalogError,
        )
        models = body.get("models")
        if not isinstance(models, list):
            raise CatalogError("malformed response from Ollama: missing 'models'")
        names: list[str] = []
        for entry in models:
            name = entry.get("name") if isinstance(entry, dict) else None
            if not isinstance(name, str):
                raise CatalogError("malformed response from Ollama: model without a 'name'")
            names.append(name)
        return names
