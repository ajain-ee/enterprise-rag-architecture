## Why
S3 stores any bytes it is given. A browser that saved an HTML error page as `circular.pdf`, or a cut-off download, would be registered as a valid version, and every later phase (parse, chunk, embed) would fail on it or index garbage. S3 left a gate seam for this (`Gate`, empty by default); S4 fills it with PDF checks and gives rejected files somewhere to go that is not `raw/` and not the registry's `versions`.

## What Changes
- Add a `PdfParser` port in `rag.ports`: `page_count(data) -> int`, raising `PdfError` when the bytes cannot be opened as a PDF. Application code sees pages, not library types.
- Add a `pypdfium2` adapter (`adapters/pypdfium2/`), chosen in ADR-0004 over PyMuPDF (AGPL). New dependency: `pypdfium2`.
- Add three PDF gates in `core/corpus/`, run in order and stopping at the first rejection: `%PDF` sniff, opens, has at least one page. They apply to candidates whose name ends in `.pdf`; other names pass (EDGAR may deliver HTML).
- Add a `QuarantineReason` code set (`not_pdf`, `unreadable`, `no_pages`). **BREAKING (internal):** `GateRejection` carries a reason code plus a message, and a rejection now produces the `quarantined` outcome instead of `failed`.
- Add `FetchOutcome.QUARANTINED`. `fetch_events.outcome` is an unconstrained `VARCHAR`, so no migration is needed.
- On rejection, write the bytes with `put_if_absent` to `quarantine/<source>/<document_id>/<sha256>.bin`, then record a `quarantined` event with the reason code in `detail`. No `versions` row is created. The same bad file is not written twice; a corrected file ingests as the next `v<N>`.
- `rag corpus ingest` installs the gates, prints quarantined files with their reason code, counts them in the summary, and exits 1 when any file was quarantined.
- ADR-0004 amendment with the S4 decisions, and `AGENTS.md` port list updated. The ADR stays Proposed: two of its evidence items (EDGAR through the same pipeline, `corpus stats` sample) belong to S5 and S13.

Not in change: a `quarantine` registry table or migration, listing or releasing quarantined files, treating the `quarantine/` prefix in `corpus verify` (S7), page text extraction and scanned-page detection (S13), Docling and OCR (Phase 4), EDGAR (S5).

## Capabilities
### New Capabilities
- `pdf-parser`: `PdfParser` port contract and the pypdfium2 adapter behaviour.

### Modified Capabilities
- `corpus-ingest`: gates reject into quarantine (new outcome, key scheme, idempotency), PDF gates and reason codes, run result counts quarantined files.
- `cli`: `corpus ingest` installs the gates, reports quarantined files, exits 1 on them.

## Impact
- New code: `src/rag/ports/pdf_parser.py`, `src/rag/adapters/pypdfium2/`, `src/rag/core/corpus/gates.py`. Changed: `src/rag/core/corpus/ingest.py` (`GateRejection`, quarantine path, `IngestResult.quarantined`), `src/rag/core/corpus/registry.py` (`FetchOutcome`), `src/rag/cli/corpus.py`, `pyproject.toml` and `uv.lock`.
- Tests: new `tests/adapters/pypdfium2/`, `tests/core/corpus/test_gates.py`; updated gate tests in `tests/core/corpus/test_ingest.py` and CLI tests. Fixtures are generated in tests (valid, truncated, zero-page, HTML renamed `.pdf`); no binary files are committed.
- Docs: ADR-0004 amendment (status stays Proposed), `AGENTS.md` port list.
- Later steps: S7 must treat `quarantine/` as expected, not orphaned; S13 adds text and scanned detection to the same port.
