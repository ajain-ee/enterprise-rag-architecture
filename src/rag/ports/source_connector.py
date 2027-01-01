from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime


class SourceError(Exception):
    """Raised when a source connector call fails.

    Connectors raise this with ``from err`` so the provider exception stays
    available as ``__cause__``.
    """


class SourceNotFound(SourceError):
    """Raised when ``fetch`` is called for an item that no longer exists."""


@dataclass(frozen=True)
class Candidate:
    """One item a source offers. ``name`` is the relative ``/``-separated path
    used to match the manifest; ``locator`` identifies the item in its source."""

    locator: str
    name: str
    size_bytes: int
    modified_at: datetime | None = None


@dataclass(frozen=True)
class FetchedItem:
    data: bytes
    headers: Mapping[str, str] = field(default_factory=dict)


class SourceConnector(ABC):
    """Read-only view of a document source. Never writes storage or the registry."""

    @abstractmethod
    def discover(self) -> list[Candidate]:
        """Return the items the source currently offers, sorted by ``name``."""

    @abstractmethod
    def fetch(self, candidate: Candidate) -> FetchedItem:
        """Return the bytes and headers for ``candidate``.

        Raises ``SourceNotFound`` if the item no longer exists.
        """
