# ADR-0006: PDF library and the `PdfParser` port

- Status: Proposed
- Phase: 1 — Data Platform Foundation (extended in Phase 4)
- Date: 2026-12-30
- Changes: none yet

## Context
`PLAN.md` named PyMuPDF for page counts, scanned-page detection (Phase 1) and the deliberately naive text extraction (Phase 2). PyPI reports PyMuPDF as dual-licensed: AGPL-3.0 or an Artifex commercial licence (checked 2026-12-30). AGPL is acceptable for a private learning repo but is commonly blocked in enterprise settings when software is networked or shipped. The aim of this project includes patterns that transfer to real projects.

## Decision
- **Drop PyMuPDF.** Use **`pypdfium2`** (BSD-3 / Apache-2.0 per PyPI, PDFium engine) for page count, metadata, scanned-page detection and naive text extraction.
- **One library to start.** `pypdf` is redundant with pypdfium2 for these jobs. `pdfplumber` (MIT) is added only if a table heuristic is wanted.
- **`PdfParser` port** (`src/rag/ports/`): the application sees pages and text, not library types. Phase 1 adapter: pypdfium2, introduced in P1.S4 because the ingest gates ("opens, has pages") need it; P1.S13 only adds profiling on top. Phase 4 adds Docling (MIT), optionally Marker, behind the same port, with an OCR route for scanned pages.
- **Tables per document is removed from Phase 1.** It cannot be measured reliably without a layout model; it moves to Phase 4.

## Alternatives considered
- **Keep PyMuPDF.** Best-known and capable, but AGPL; replacing it costs little at this stage.
- **pypdf only.** Permissive but weaker for text-vs-scanned detection and rendering.
- **pdfplumber as the main library.** Good table heuristics, but a different engine (pdfminer.six) and slower; kept optional.
- **Cloud parsers (Textract, Document Intelligence, Document AI).** Not local-first; revisit in Phase 15.

## Consequences
- Easier: no copyleft question in a real-project transfer; one engine to reason about.
- Harder: pypdfium2's text extraction may differ slightly from PyMuPDF's on some PDFs, and the naive baseline will inherit that. Measure on the real corpus before relying on the "scanned" heuristic.
- Marker's code is Apache-2.0 on PyPI, but its model weights may carry separate terms (unverified); check before adopting.
- `docs/ai-tooling-landscape.md` still lists PyMuPDF as a candidate; update it when this ADR is accepted.

## Evidence to accept
- `corpus stats` reports pages and scanned pages on the real corpus; a hand-checked sample of ~5 documents agrees.
- Naive extraction runs end to end through `rag ask` (Phase 2) with no PyMuPDF dependency.
- `uv.lock` contains no PyMuPDF.
