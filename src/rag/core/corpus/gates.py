from __future__ import annotations

from rag.core.corpus.ingest import Gate, GateRejection, QuarantineReason
from rag.ports.pdf_parser import PdfError, PdfParser
from rag.ports.source_connector import Candidate

SNIFF_WINDOW = 1024
PDF_MAGIC = b"%PDF"


def _is_pdf_name(candidate: Candidate) -> bool:
    return candidate.name.lower().endswith(".pdf")


def sniff_gate(candidate: Candidate, data: bytes) -> GateRejection | None:
    if not _is_pdf_name(candidate):
        return None
    if PDF_MAGIC not in data[:SNIFF_WINDOW]:
        return GateRejection(QuarantineReason.NOT_PDF, f"no %PDF header in the first {SNIFF_WINDOW} bytes")
    return None


def opens_gate(parser: PdfParser) -> Gate:
    def gate(candidate: Candidate, data: bytes) -> GateRejection | None:
        if not _is_pdf_name(candidate):
            return None
        try:
            parser.page_count(data)
        except PdfError as err:
            return GateRejection(QuarantineReason.UNREADABLE, str(err))
        return None

    return gate


def pages_gate(parser: PdfParser) -> Gate:
    def gate(candidate: Candidate, data: bytes) -> GateRejection | None:
        if not _is_pdf_name(candidate):
            return None
        try:
            count = parser.page_count(data)
        except PdfError as err:
            return GateRejection(QuarantineReason.UNREADABLE, str(err))
        if count < 1:
            return GateRejection(QuarantineReason.NO_PAGES, "the PDF has no pages")
        return None

    return gate


def pdf_gates(parser: PdfParser) -> tuple[Gate, ...]:
    """Sniff, then open, then check pages; ingest stops at the first rejection."""
    return (sniff_gate, opens_gate(parser), pages_gate(parser))
