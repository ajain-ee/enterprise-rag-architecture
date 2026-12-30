from __future__ import annotations

from abc import ABC, abstractmethod


class CatalogError(Exception):
    """Raised when the installed-model list cannot be read from a provider."""


class ModelCatalog(ABC):
    @abstractmethod
    def list_models(self) -> list[str]:
        """Return the names of models installed on the provider."""
