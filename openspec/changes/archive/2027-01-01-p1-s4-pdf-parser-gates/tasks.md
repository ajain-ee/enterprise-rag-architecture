## 1. PdfParser port and pypdfium2 adapter
- [x] 1.1 `uv add pypdfium2`; confirm it imports on this machine and `uv.lock` has no PyMuPDF
- [x] 1.2 Create `src/rag/ports/pdf_parser.py` with `PdfParser` (`page_count(data) -> int`) and `PdfError`; export from `rag.ports`
- [x] 1.3 Add shared PDF fixture helpers in `tests/` (valid n-page PDF generated with pypdfium2, truncated half, zero-page (hand-written empty page tree), HTML bytes). Checked: pdfium refuses zero-page documents, so design and spec now say `unreadable` for them and test `no_pages` with a fake parser
- [x] 1.4 Write tests `tests/adapters/pypdfium2/`: 3-page count, HTML, truncated with `__cause__`, empty bytes, document closed on success and on failure (no encrypted-PDF test: no fixture can be generated); confirm they fail
- [x] 1.5 Implement `src/rag/adapters/pypdfium2/parser.py` and `__init__.py` (`Pypdfium2PdfParser`); run tests until they pass

## 2. Registry outcome
- [x] 2.1 Test: a file migrated to `0001` records and reads back a `quarantined` event
- [x] 2.2 Add `FetchOutcome.QUARANTINED`; confirm no migration revision is needed

## 3. Gates and quarantine in ingest
- [x] 3.1 Update the S3 gate tests in `tests/core/corpus/test_ingest.py` to the new behaviour (rejection quarantines, `GateRejection(code, message)`); add quarantine tests: object bytes and key, no version row, repeat run writes nothing new and adds an event, different bad bytes get their own key, corrected file becomes next version, bad file after `v1` leaves `v1` intact, `ObjectStoreError` on the quarantine write is `failed` with no event, exactly one event per candidate, counts match events
- [x] 3.2 Create `src/rag/core/corpus/gates.py`: `QuarantineReason`, sniff / opens / pages gates and `pdf_gates(parser)`; tests in `tests/core/corpus/test_gates.py` using a fake parser (sniff fails before parser is called, order, `.pdf` name rule case-insensitive, non-PDF name passes, junk before `%PDF` passes, 1024-byte window) and the real adapter (HTML, truncated, zero-page as `unreadable`, valid); `no_pages` via a fake parser returning 0
- [x] 3.3 Change `GateRejection` to `(code, message)`, add `quarantine_key()`, the quarantine path in `_process`, and `IngestResult.quarantined` / `quarantined_items`; make 3.1 and 3.2 pass
- [x] 3.4 Export new names from `rag.core.corpus`
- [x] 3.5 Run the S3 ingest tests on `S3ObjectStore` against moto; confirm quarantine and gates behave the same

## 4. CLI
- [x] 4.1 Update tests in `tests/cli/` for the new spec: HTML renamed pdf and truncated PDF are printed as quarantined with code, object under `quarantine/`, nothing under `raw/`, exit 1; valid PDFs still store and exit 0; summary line has the `quarantined` count
- [x] 4.2 Install `pdf_gates(Pypdfium2PdfParser())` in `corpus_ingest`; print quarantined lines and the new summary; exit 1 on quarantined or failed
- [x] 4.3 Confirm `uv run rag corpus ingest --help` is unchanged apart from its docstring

## 5. Docs and gates
- [x] 5.1 ADR-0004: S4 amendment (page_count-only port, quarantine as prefix plus event, gates by name, exit code), status stays Proposed because two evidence items belong to S5 and S13; `AGENTS.md` port list gains `SourceConnector`, `ObjectStore`, `PdfParser`; parser row in `docs/ai-tooling-landscape.md`
- [x] 5.2 Note in the ADR-0003 or ADR-0004 amendment that S7 must treat `quarantine/` as expected
- [x] 5.3 Try it: put an HTML file renamed `.pdf` and a truncated PDF in a scratch landing dir against a scratch registry and store, run `rag corpus ingest`, and confirm both land in quarantine
- [x] 5.4 `uv run ruff check .`, `uv run pytest`, `uv run validate-agent-context` all pass
