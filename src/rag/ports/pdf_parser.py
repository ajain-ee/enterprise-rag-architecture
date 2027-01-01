from __future__ import annotations

from abc import ABC, abstractmethod


class PdfError(Exception):
    """Raised when bytes cannot be opened as a PDF.

    Adapters raise this with ``from err`` so the provider exception stays
    available as ``__cause__``.
    """


class PdfParser(ABC):
    """Reads PDF bytes. The application sees pages, not library types."""

    @abstractmethod
    def page_count(self, data: bytes) -> int:
        """Return the number of pages, or raise ``PdfError`` if ``data`` is not an openable PDF."""
