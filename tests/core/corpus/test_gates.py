from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pdf_helpers import HTML_BYTES, make_pdf, truncated_pdf, zero_page_pdf

from rag.adapters.pypdfium2 import Pypdfium2PdfParser
from rag.core.corpus import QuarantineReason
from rag.core.corpus.gates import pdf_gates
from rag.ports.pdf_parser import PdfError, PdfParser
from rag.ports.source_connector import Candidate


class FakeParser(PdfParser):
    def __init__(self, pages: int = 1, error: str | None = None) -> None:
        self.pages = pages
        self.error = error
        self.calls = 0

    def page_count(self, data: bytes) -> int:
        self.calls += 1
        if self.error:
            raise PdfError(self.error)
        return self.pages


def cand(name: str = "rbi/x.pdf") -> Candidate:
    return Candidate(locator=f"/l/{name}", name=name, size_bytes=0, modified_at=datetime(2027, 1, 1, tzinfo=UTC))


def first_rejection(parser: PdfParser, name: str, data: bytes):
    for gate in pdf_gates(parser):
        rejection = gate(cand(name), data)
        if rejection is not None:
            return rejection
    return None


def test_html_renamed_pdf_is_not_pdf_and_parser_is_not_called() -> None:
    parser = FakeParser()

    rejection = first_rejection(parser, "rbi/x.pdf", HTML_BYTES)

    assert rejection is not None and rejection.code is QuarantineReason.NOT_PDF
    assert parser.calls == 0


def test_parser_error_is_unreadable_with_message() -> None:
    rejection = first_rejection(FakeParser(error="Data format error"), "rbi/x.pdf", b"%PDF-1.7 junk")

    assert rejection is not None and rejection.code is QuarantineReason.UNREADABLE
    assert "Data format error" in rejection.message


def test_zero_pages_is_no_pages() -> None:
    rejection = first_rejection(FakeParser(pages=0), "rbi/x.pdf", b"%PDF-1.7")

    assert rejection is not None and rejection.code is QuarantineReason.NO_PAGES


def test_valid_pdf_passes() -> None:
    assert first_rejection(FakeParser(pages=2), "rbi/x.pdf", b"%PDF-1.7") is None


def test_gates_are_ordered_sniff_then_opens_then_pages() -> None:
    gates = pdf_gates(FakeParser(error="bad"))

    assert gates[0](cand(), HTML_BYTES).code is QuarantineReason.NOT_PDF
    assert gates[1](cand(), b"%PDF").code is QuarantineReason.UNREADABLE


@pytest.mark.parametrize("name", ["rbi/X.PDF", "rbi/x.Pdf"])
def test_pdf_name_rule_is_case_insensitive(name: str) -> None:
    rejection = first_rejection(FakeParser(), name, HTML_BYTES)

    assert rejection is not None and rejection.code is QuarantineReason.NOT_PDF


def test_non_pdf_name_is_not_gated() -> None:
    parser = FakeParser(error="would fail")

    assert first_rejection(parser, "sec/filing.htm", HTML_BYTES) is None
    assert parser.calls == 0


def test_junk_before_header_passes_the_sniff() -> None:
    assert first_rejection(FakeParser(), "rbi/x.pdf", b"\n\n junk " + b"%PDF-1.4") is None


def test_header_beyond_the_window_is_rejected() -> None:
    assert first_rejection(FakeParser(), "rbi/x.pdf", b"x" * 1024 + b"%PDF-1.4").code is QuarantineReason.NOT_PDF


def test_header_inside_the_window_passes() -> None:
    assert first_rejection(FakeParser(), "rbi/x.pdf", b"x" * 1020 + b"%PDF") is None


# ---- real adapter -----------------------------------------------------------


def test_real_adapter_html_truncated_zero_page_and_valid() -> None:
    parser = Pypdfium2PdfParser()

    assert first_rejection(parser, "rbi/x.pdf", HTML_BYTES).code is QuarantineReason.NOT_PDF
    assert first_rejection(parser, "rbi/x.pdf", truncated_pdf()).code is QuarantineReason.UNREADABLE
    assert first_rejection(parser, "rbi/x.pdf", zero_page_pdf()).code is QuarantineReason.UNREADABLE
    assert first_rejection(parser, "rbi/x.pdf", make_pdf(2)) is None
