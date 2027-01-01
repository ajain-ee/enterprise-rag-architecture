## Context
S3 (`p1-s3-ingest-drop-folder`) built `ingest()` with a gate seam: `Gate = Callable[[Candidate, bytes], GateRejection | None]`, run after the hash and before any write, with a rejection reported as `failed`. S3 decisions that S4 builds on: versions describe what exists and events describe what we did (decision 10); bytes are written before the registry row (1); `put_if_absent` returns a bool (2). ADR-0004 names `pypdfium2` and the `PdfParser` port; ADR-0004 stays Proposed; it is accepted once its evidence list can be checked (S13).

## Goals / Non-Goals
**Goals:**
- A `PdfParser` port and pypdfium2 adapter; three gates; quarantine with reason codes.
- Rejected bytes are kept for inspection, never reach `raw/`, never become a version.
- Re-running on the same bad file writes nothing new.

**Non-Goals:**
- Quarantine registry table, release or listing commands, `corpus verify` handling of the prefix (S7).
- Text extraction, scanned-page detection, profiling (S13); Docling and OCR (Phase 4).
- Any change to hashing, versioning, matching or the crash-recovery rules from S3.

## Decisions

**1. Quarantine is an object prefix plus a fetch event, not a table.** A rejected file is not a document version, so it gets no `versions` row (S3 decision 10). The bytes go to `quarantine/<source>/<document_id>/<sha256>.bin` and a `quarantined` event carries locator, `document_id`, sha256 and the reason.
Alternative: a `quarantine` table (needs Alembic revision `0002`, duplicates what events already hold for 25 files). Rejected for now; a view over events can be added later without losing history.

**2. Same write order as S3: bytes first, event last.** A crash between them leaves an unreferenced object and the next run records the event. `<source>` uses the same slug rule as `object_key`. The key contains the sha256, so it is content-addressed: re-running on the same bytes finds the key present (`put_if_absent` returns `False`) and only records a new event; different bad bytes get a different key and cannot overwrite the first. On `False` the existing object is not re-read: the key is derived from our own hash, so a mismatch would mean outside tampering, which `corpus verify` (S7) is for.
Extension is `.bin` because the bytes are untrusted and S3 decision 9 already chose not to sniff extensions.

**3. Rejections always quarantine.**
```
fetch ─► sha256 ─► gates ─reject─► put_if_absent(quarantine key) ─► event QUARANTINED(code: message)
                     │pass                                              (no version row)
                     ▼
                  unchanged check ─► … S3 flow …
```
`GateRejection(code: QuarantineReason, message: str)` replaces `GateRejection(reason: str)`. `detail` is `"<code>: <message>"`, so the code is greppable in `fetch_events`. Generic `failed` stays for I/O problems (fetch, store, registry), which are not the file's fault. If writing the quarantine object fails, the outcome is `failed` with the store error, and the bytes are not lost because the source file is still in the landing folder.

**4. Gates are ordered and cheap-first.**
| Order | Gate | Reason code | Check |
|---|---|---|---|
| 1 | sniff | `not_pdf` | bytes start with `%PDF` within the first 1024 bytes (the header may follow junk, as the PDF spec allows) |
| 2 | opens | `unreadable` | `PdfParser.page_count` does not raise `PdfError` |
| 3 | pages | `no_pages` | page count is at least 1 |
The opens and pages gates share one parser call; the factory returns three gate callables that cache nothing, so the second call is a second parse. At 25 files this is cheaper than a cache with invalidation rules. If profiling ever shows otherwise, merge them. The sniff gate means `pypdfium2` never sees an HTML page.
Verified 2027-01-01 with pypdfium2 5.16.1: pdfium refuses to open a PDF with an empty page tree ("Failed to load document"), so with this adapter a zero-page PDF is quarantined as `unreadable` and `no_pages` cannot fire. The third gate stays as a port-level guarantee (a `PdfParser` may legitimately return 0, for example a future adapter) and is tested with a fake parser.

**5. Gates apply by candidate name.** Gates are installed once for the run, but each checks `candidate.name` ends in `.pdf` (case-insensitive) and passes otherwise. EDGAR (S5) filings can be HTML, and the manifest `filename` is the source of truth for type (S3 decision 9).

**6. `PdfParser` is as small as the gates need.** `page_count(data: bytes) -> int`, and `PdfError` (preserving `__cause__`). ADR-0004 describes "pages and text", but text has no consumer until S13, and adding it now would be untested surface. S13 extends the same port.
Adapter `Pypdfium2PdfParser` wraps `pypdfium2.PdfDocument(data)`, closes the document in `finally`, and maps `PdfiumError` (and `ValueError`/`TypeError` for bad input) to `PdfError` `from err`. Any other exception propagates as a bug.

**7. No new outcome handling in the registry.** `FetchOutcome.QUARANTINED = "quarantined"`. Migration 0001 declares `outcome VARCHAR NOT NULL` with no `CHECK`, and old rows are unaffected, so no revision is added. (This was read from the migration, and a test opens a migrated file and records a `quarantined` event.)

**8. CLI exit code.** A quarantined file exits 1, like `failed`: a regulatory document missing from the corpus should not pass silently. Output line: `quarantined  <name>  <code>: <message>`. The summary gains `quarantined N`.

**9. Module layout.**
```
ports/pdf_parser.py                 PdfParser, PdfError
adapters/pypdfium2/{__init__,parser}.py   Pypdfium2PdfParser
core/corpus/gates.py                QuarantineReason, sniff/opens/pages gates, pdf_gates(parser)
core/corpus/ingest.py               GateRejection(code, message), quarantine path, quarantine_key()
core/corpus/registry.py             + FetchOutcome.QUARANTINED
cli/corpus.py                       installs pdf_gates(Pypdfium2PdfParser())
```
`core/corpus` depends on the `PdfParser` port only; the adapter is chosen in the CLI.

## Risks / Trade-offs
- **Quarantined files have no row of their own.** "What is in quarantine?" means querying events or listing the prefix. S7 must treat `quarantine/` as expected. Accepted for 25 files.
- **Corrupt PDFs that pdfium still opens.** "Opens and has pages" does not prove every page renders. Deliberate: S13 and Phase 4 find deeper damage.
- **Password-protected PDFs** should raise a pdfium error and be quarantined as `unreadable`, with pdfium's wording kept in the message. Not verified: pypdfium2 cannot write an encrypted PDF, so there is no fixture.
- **Gate cost on re-runs.** Unchanged files are parsed again each run, because gates run before the unchanged check (S3 decision 11). Accepted; measured cost is small at this size.
- **pypdfium2 on Apple Silicon** ships wheels; verified at dependency-add time.

## Open Questions
- None blocking. A quarantine listing or release command is deferred until a real file needs it.
