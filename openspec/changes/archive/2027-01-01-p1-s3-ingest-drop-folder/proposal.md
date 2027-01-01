## Why

The manifest (S1) says what we want, the `ObjectStore` (S2) can hold bytes, and the registry (S2b, S2c) can record versions, but nothing yet moves a file from `data/landing/` into the store. S3 is the first ingest: it has to be safe to run twice, because pipelines get retried, and it has to keep every past version readable, because answers must trace back to specific bytes. ADR-0003 (amended 2026-12-31) already decided the shape: readable versioned keys, the sha256 in the registry, idempotency by registry lookup. What is missing is the code, and one store primitive that the new key scheme needs: a create-only write, because a `v<N>` key must never be silently overwritten.

## What Changes

- Add `put_if_absent(key, data) -> bool` to the `ObjectStore` port. It stores the bytes and returns `True` only if the key did not exist; otherwise it leaves the existing object untouched and returns `False`. First task of the change.
  - `LocalFsStore`: write a temp file, then create the final name with a hard link (fails if it exists), so the create is atomic and never replaces.
  - `S3ObjectStore`: conditional `PutObject` with `If-None-Match: *`. Checked against moto 5.2.7 on 2027-01-01: the first put returns 200, a second returns `412 PreconditionFailed` and the original bytes stay. Real AWS and other S3-compatible endpoints are not tested.
- Add a `SourceConnector` port in `rag.ports`: `discover()` returns candidates (locator, relative name, size, optional modified time); `fetch(candidate)` returns bytes plus a headers mapping. Connectors never write storage or the registry.
- Add a drop-folder connector (`adapters/dropfolder/`) over `data/landing/`.
- Add the ingest step in `core/corpus/`: match each candidate to a manifest document by its relative path, hash the bytes, compare with `latest_version`, and either skip (same hash) or store as the next `v<N>` under `raw/<source>/<document_id>/v<N>.<ext>`, then record the version and a fetch event. Order is bytes first, registry row last. A leftover object from an interrupted run is adopted if its hash matches and reported as a failure if it does not.
- The ingest step runs an ordered list of gate callables between fetch and store. The list is empty in S3; S4 fills it (PDF sniffing, quarantine).
- Add `rag corpus ingest` (a run summary: stored, unchanged, unregistered, failed, and manifest documents with no file).
- Add an `ingest` section to the config with the landing directory (default `data/landing`), validated at load.

Not in this change: PDF sniffing, opening files, quarantine and reason codes (S4), the EDGAR connector and conditional GET (S5), `corpus verify` and the lockfile (S7), streaming or multipart reads (the port stays bytes-only), concurrent ingest (unsupported; the registry lock error is the guard), and a fetch-event outcome for quarantine.

## Capabilities

### New Capabilities
- `source-connector`: the `SourceConnector` port contract (candidates, fetch, read-only rule, error behaviour) and the drop-folder adapter.
- `corpus-ingest`: the ingest step: manifest matching, change detection by hash, versioned keys, put-then-record ordering, orphan adoption, fetch-event outcomes, the gate seam, and the run summary.

### Modified Capabilities
- `object-store`: gains `put_if_absent` with the same contract on both adapters.
- `config-loader`: settings gain an `ingest` section with a validated `landing_dir`.
- `cli`: the `corpus` group gains `ingest`.

## Impact

- New code: `src/rag/ports/source_connector.py`, `src/rag/adapters/dropfolder/`, `src/rag/core/corpus/ingest.py` (exported from `rag.core.corpus`), an `ingest` command in `src/rag/cli/corpus.py`. Changed: `src/rag/ports/object_store.py`, `src/rag/adapters/localfs/object_store.py`, `src/rag/adapters/s3/object_store.py`, `src/rag/config/models.py`, `config.yaml`.
- Tests: the shared `ObjectStore` contract suite gains `put_if_absent` cases (runs on both backends against moto); new tests under `tests/adapters/`, `tests/core/corpus/`, `tests/cli/`, `tests/config/`. Interrupted-run tests use a store or registry wrapper that fails on demand.
- Dependencies: none new.
- Docs: ADR-0003 and ADR-0004 get short amendments (`put_if_absent`, match rule, key source slug). `AGENTS.md` port list is updated at S4 when ADR-0004 is accepted, not here.
- Later steps: S4 adds gates and quarantine outcomes; S5 is a second connector through the same port; S7 reconciles registry rows against stored objects.
