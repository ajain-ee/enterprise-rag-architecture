# ADR-0004: Ingestion ports and PDF library

- Status: Proposed
- Phase: 1 — Data Platform Foundation (`PdfParser` extended in Phase 4)
- Date: 2026-12-30
- Changes: none yet
- Merges the earlier drafts "SourceConnector and ObjectStore ports" and "PDF library and PdfParser port".

## Context
ADR-0001 put model-facing capabilities behind ports. Ingestion has the same need: sources vary (drop folder, API, later S3 or SharePoint), storage must move from local disk to S3, ADLS or GCS without touching business logic, and PDF handling must not tie us to one library. `AGENTS.md` currently lists four ports (`LLMClient`, `Embedder`, `VectorStore`, `Reranker`).

`PLAN.md` named PyMuPDF for page counts, scanned detection and naive extraction. PyPI reports PyMuPDF as dual-licensed AGPL-3.0 or Artifex commercial (checked 2026-12-30). AGPL is fine for a private learning repo but is commonly blocked in enterprises when software is networked or shipped, and this project aims at transferable patterns.

## Decision
- **`SourceConnector`** (`src/rag/ports/`): `discover()` returns candidate documents with metadata; `fetch(candidate)` returns bytes plus headers (ETag, Last-Modified, content type). Phase 1 adapters: drop folder and EDGAR. Connectors never write storage or the registry.
- **`ObjectStore`** (`src/rag/ports/`): key-based `put`, `get`, `exists`, `list`, `delete`. Callers use keys such as `raw/<sha256>.pdf`, never filesystem paths. Phase 1 adapter: local filesystem. A contract test suite runs against the local adapter and an S3-style backend using **moto** in-process, so the port is not a thin wrapper over `pathlib`. A cloud-capable adapter (`fsspec` or Apache OpenDAL) is chosen when the first non-local adapter is written.
- **`PdfParser`** (`src/rag/ports/`): the application sees pages and text, not library types. Phase 1 adapter: **`pypdfium2`** (BSD-3 / Apache-2.0 per PyPI, PDFium engine), introduced in P1.S4 because the ingest gates ("opens, has pages") need it; P1.S13 adds profiling on top. Phase 4 adds Docling (MIT), optionally Marker, behind the same port, with an OCR route for scanned pages.
- **Drop PyMuPDF.** `pypdf` is redundant with pypdfium2 for these jobs; `pdfplumber` (MIT) is added only if a table heuristic is wanted.
- **Tables per document is removed from Phase 1**: it cannot be measured reliably without a layout model, so it moves to Phase 4.
- **Update `AGENTS.md`** to list the three new ports, and the parser row in `docs/ai-tooling-landscape.md`, once this ADR is accepted.

## Alternatives considered
- **MinIO as the local S3.** Rejected: the `minio/minio` repository is archived (last release 2025-10-15) and AGPL-licensed.
- **LocalStack.** Rejected: its main repository is archived (checked 2026-12-30 via the GitHub API).
- **SeaweedFS, Azurite, fake-gcs-server.** Maintained and permissively licensed; optional spikes, not required for Phase 1.
- **Using `pathlib` directly.** Fastest, but forecloses the cloud move.
- **dlt or Airbyte as the connector layer.** Not rejected: dlt is a Phase 1 spike for comparison (P1.S15); the hand-written port comes first so the problems are understood.
- **Keep PyMuPDF.** Best-known and capable, but AGPL; replacing it costs little at this stage.
- **pypdf only.** Permissive but weaker for scanned detection and rendering.
- **pdfplumber as the main library.** Good table heuristics but a different, slower engine (pdfminer.six); kept optional.
- **Cloud parsers (Textract, Document Intelligence, Document AI).** Not local-first; revisit in Phase 15.

## Consequences
- Easier: adding a source, a storage backend or a parser is a new adapter with unchanged ingestion code; no copyleft question when transferring the pattern to a real project.
- Harder: three new abstractions to maintain and test; keys-only discipline must be enforced in review; pypdfium2's text extraction may differ slightly from PyMuPDF's, and the naive baseline inherits that, so check the scanned heuristic on the real corpus.
- Local emulators differ from real services in edge cases (consistency, permissions, eventing); a green local run is evidence about our logic, not about the cloud.
- Marker's code is Apache-2.0 on PyPI but its model weights may carry separate terms (unverified); check before adopting.

## Evidence to accept
- Drop folder and EDGAR run through the same pipeline with no source-specific code downstream.
- The `ObjectStore` contract suite passes on the local adapter and on moto; no module outside the adapter touches storage paths.
- A truncated PDF and an HTML file renamed `.pdf` both land in quarantine through the `PdfParser` gate.
- `corpus stats` agrees with a hand-checked sample of about five documents; `uv.lock` contains no PyMuPDF.
