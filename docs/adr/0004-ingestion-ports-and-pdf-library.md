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
- **`ObjectStore`** (`src/rag/ports/`): key-based `put`, `get`, `exists`, `list`, `delete`. Callers use keys such as `raw/rbi/<document_id>/v1.pdf` (see the ADR-0003 amendment of 2026-12-31), never filesystem paths. Phase 1 adapter: local filesystem. A contract test suite runs against the local adapter and an S3-style backend using **moto** in-process, so the port is not a thin wrapper over `pathlib`. A cloud-capable adapter (`fsspec` or Apache OpenDAL) is chosen when the first non-local adapter is written.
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

## Amendment: P1.S2 (`ObjectStore`), 2026-12-31
Decisions taken while implementing `p1-s2-object-store-port`. The ADR status stays **Proposed**; it is accepted at P1.S4 when all three ports exist and the evidence list above can be checked, and `AGENTS.md` lists the new ports then.

- **Contract port, not a thin S3 wrapper.** Callers catch `ObjectNotFound` and `ObjectStoreError`. Every mapped error is raised `from err`, so the provider exception stays in `__cause__`. Failures that are not a known category (missing bucket, access denied, throttling, timeouts, unreachable endpoint) are wrapped generically and never reported as "not found".
- **Semantics follow S3 where it is well defined:** `put` overwrites (keys are content hashes, so the connector, not the store, polices different bytes under one key); `delete` of a missing key succeeds; `list` is a sorted plain string-prefix match.
- **Bytes only.** Streaming, multipart, `stat`, checksums and metadata are deferred; at 25 PDFs and a few 10-Ks on 16 GB the memory assumption is acceptable. S7 (`corpus verify`) re-hashes via `get`.
- **Key convention is a project rule** (`validate_key`), not an S3 requirement. `LocalFsStore` enforces it and checks its root (including symlinks); `S3ObjectStore` does not, and a test shows `raw//a` is stored.
- **Reference remote adapter: boto3** (`adapters/s3/`), with a configurable endpoint. boto3 is a dependency but not cloud-only: it talks to any S3-compatible endpoint, and credentials come from its default chain, never from `config.yaml`.
- **moto runs as a server** (`ThreadedMotoServer`, HTTP on localhost), not as a decorator. `@mock_aws` patches botocore in-process and would not serve s3fs (aiobotocore) or OpenDAL (Rust); an endpoint serves all of them.
- **fsspec and OpenDAL are deferred** to an optional comparison spike (proposed as P1.S17, needs approval to edit `PLAN.md`). The shared contract suite is the harness: a new adapter is one more fixture parameter.
- **Limits of the evidence.** moto differs from real S3 in consistency, IAM, throttling and latency. A green run shows our logic and the S3 API shape, not cloud readiness. Access-denied is not tested because it was not simulated.

## Amendment: key scheme, 2026-12-31
ADR-0003 now uses readable versioned keys with the sha256 in the registry. Effects on this ADR: the S2 remark that "keys are content hashes, so the connector polices different bytes under one key" no longer holds. The ingest step must never `put` to an existing key. A conditional-create method `put_if_absent` is added to `ObjectStore` in the P1.S3 change. The connector contract (`discover`, `fetch`, never writes storage or registry) is unchanged; the manifest match happens in the ingest step, not in the connector.

## Amendment: P1.S3 (`SourceConnector`, `put_if_absent`), 2027-01-01
Decisions taken while implementing `p1-s3-ingest-drop-folder`. The ADR status stays **Proposed**; `AGENTS.md` still gets the new ports when the ADR is accepted at P1.S4.

- **`put_if_absent(key, data) -> bool`** on `ObjectStore`: `True` if created, `False` if the key already held an object (left unchanged). "Exists" is a normal outcome, not an exception, because only the caller holding the hash can tell an interrupted earlier run from a conflict. Other failures raise `ObjectStoreError`.
- **Local mechanism:** temp file in the target directory, then `os.link` to the final name, which fails if the name exists; the content is complete before the name appears. **S3 mechanism:** one `PutObject` with `If-None-Match: *`; a `412 PreconditionFailed` maps to `False`, any other error (including a `409` from racing writers on real S3) is an error, never `False`.
- **Limit of the evidence.** The precondition was verified against moto 5.2.7 only (first put 200, second 412, original bytes intact). Real S3 and other S3-compatible servers are untested; one that ignores the header would overwrite.
- **`SourceConnector`** as decided: `discover()` returns `Candidate(locator, name, size_bytes, modified_at)`, `fetch(candidate)` returns `FetchedItem(data, headers)`, failures are `SourceError` / `SourceNotFound` with `__cause__`. `name` is the relative path used for manifest matching; the match happens in the ingest step, not the connector.
- **Drop-folder adapter** skips hidden files and directories (macOS leaves `.DS_Store`), skips symlinks that resolve outside the root, and raises `SourceError` for a missing root instead of returning an empty list.

## Amendment: P1.S4 (`PdfParser`, gates, quarantine), 2027-01-01
Decisions taken while implementing `p1-s4-pdf-parser-gates`. All three ports now exist, so `AGENTS.md` lists them. The ADR status stays **Proposed**: two evidence items above cannot be checked yet (EDGAR through the same pipeline is P1.S5; `corpus stats` against a hand-checked sample is P1.S13). Accept it at P1.S13.

- **Evidence met at S4:** a truncated PDF and an HTML file renamed `.pdf` both land in quarantine through the `PdfParser` gates (tests, and a run of `rag corpus ingest` on a scratch landing folder, exit code 1). `uv.lock` has `pypdfium2` 5.16.1 and no PyMuPDF.
- **`PdfParser` is `page_count(data) -> int` plus `PdfError`** (with `__cause__`). Text extraction is left to S13, when something consumes it.
- **Gates, in order:** `not_pdf` (no `%PDF` in the first 1024 bytes), `unreadable` (the parser raises `PdfError`), `no_pages` (count below 1). They apply only to names ending `.pdf`, so HTML filings from S5 pass through.
- **pdfium refuses zero-page documents** (checked with pypdfium2 5.16.1, including a hand-written empty page tree), so with this adapter they are quarantined as `unreadable`. `no_pages` is a port-level guarantee, tested with a fake parser.
- **Quarantine is an object prefix plus a fetch event, not a table.** A rejected file is not a version. Bytes go to `quarantine/<source>/<document_id>/<sha256>.bin` with `put_if_absent`; a `quarantined` event carries `detail` as `<code>: <message>`. The hash in the key makes repeats idempotent. If the quarantine write fails the outcome is `failed`. No migration: `fetch_events.outcome` is an unconstrained `VARCHAR`.
- **Exit code:** a quarantined file makes `rag corpus ingest` exit 1.
- **Carried forward to S7:** `corpus verify` must treat `quarantine/` as expected, not as orphans.
- **Not verified:** encrypted PDFs. pypdfium2 cannot write one, so there is no fixture; they should fail to open and be quarantined as `unreadable`.
