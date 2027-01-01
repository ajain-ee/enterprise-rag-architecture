from __future__ import annotations

import pypdfium2 as pdfium

from rag.ports.pdf_parser import PdfError, PdfParser


class Pypdfium2PdfParser(PdfParser):
    """``PdfParser`` backed by pypdfium2 (PDFium)."""

    def page_count(self, data: bytes) -> int:
        try:
            document = pdfium.PdfDocument(data)
        except (pdfium.PdfiumError, ValueError, TypeError) as err:
            raise PdfError(str(err)) from err
        try:
            return len(document)
        finally:
            document.close()
