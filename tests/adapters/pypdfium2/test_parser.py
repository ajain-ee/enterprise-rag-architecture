from __future__ import annotations

import pypdfium2 as pdfium
import pytest
from pdf_helpers import HTML_BYTES, make_pdf, truncated_pdf, zero_page_pdf

from rag.adapters.pypdfium2 import Pypdfium2PdfParser
from rag.ports.pdf_parser import PdfError, PdfParser


def test_implements_the_port() -> None:
    assert isinstance(Pypdfium2PdfParser(), PdfParser)


def test_counts_pages() -> None:
    assert Pypdfium2PdfParser().page_count(make_pdf(3)) == 3


def test_html_raises_pdf_error() -> None:
    with pytest.raises(PdfError):
        Pypdfium2PdfParser().page_count(HTML_BYTES)


def test_truncated_pdf_keeps_provider_cause() -> None:
    with pytest.raises(PdfError) as info:
        Pypdfium2PdfParser().page_count(truncated_pdf())

    assert isinstance(info.value.__cause__, pdfium.PdfiumError)


def test_empty_bytes_raise_pdf_error() -> None:
    with pytest.raises(PdfError):
        Pypdfium2PdfParser().page_count(b"")


def test_zero_page_pdf_is_refused_by_pdfium() -> None:
    with pytest.raises(PdfError):
        Pypdfium2PdfParser().page_count(zero_page_pdf())


def test_document_closed_on_success(monkeypatch: pytest.MonkeyPatch) -> None:
    data = make_pdf(2)
    closed: list[bool] = []
    real = pdfium.PdfDocument

    class Spy(real):  # type: ignore[misc, valid-type]
        def close(self) -> None:
            closed.append(True)
            super().close()

    monkeypatch.setattr(pdfium, "PdfDocument", Spy)

    assert Pypdfium2PdfParser().page_count(data) == 2
    assert closed == [True]


def test_document_closed_when_reading_pages_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[bool] = []

    class Broken:
        def __init__(self, _data: bytes) -> None: ...

        def __len__(self) -> int:
            raise RuntimeError("bug")

        def close(self) -> None:
            closed.append(True)

    monkeypatch.setattr(pdfium, "PdfDocument", Broken)

    with pytest.raises(RuntimeError):
        Pypdfium2PdfParser().page_count(b"%PDF-")
    assert closed == [True]

