## 1. put_if_absent on the ObjectStore port (first task)

- [x] 1.1 Add abstract `put_if_absent(key, data) -> bool` to `ObjectStore` in `src/rag/ports/object_store.py` with the contract docstring
- [x] 1.2 Add the `put_if_absent` scenarios to the shared contract suite in `tests/adapters/object_store/test_object_store_contract.py` (free key, existing key, key from plain `put`, empty data, delete then create), confirm they fail on both adapters
- [x] 1.3 Implement `LocalFsStore.put_if_absent`: validate key, temp file in the target directory, `os.link` to the final name, `FileExistsError` returns `False`, temp file removed on every path, `OSError` wrapped with `from err`
- [x] 1.4 Implement `S3ObjectStore.put_if_absent`: `put_object(..., IfNoneMatch="*")`, a 412 returns `False`, every other `ClientError` or `BotoCoreError` becomes `ObjectStoreError`
- [x] 1.5 Add adapter-specific tests: local failure mid-write leaves no object or temp file, local invalid key rejected, S3 non-412 error is not `False`, S3 missing bucket wrapped with the `ClientError` as cause
- [x] 1.6 Run `uv run pytest tests/adapters/object_store`; all contract tests pass once per adapter

## 2. SourceConnector port and drop-folder adapter

- [x] 2.1 Create `src/rag/ports/source_connector.py` with frozen `Candidate` and `FetchedItem`, `SourceConnector`, `SourceError`, `SourceNotFound`; export from `rag.ports`
- [x] 2.2 Write tests for `DropFolderConnector` first (`tests/adapters/dropfolder/`): nested names sorted, hidden files skipped, empty root, symlink out of root skipped, exact bytes, folder untouched, vanished file raises `SourceNotFound`, missing root raises `SourceError` with the path
- [x] 2.3 Implement `src/rag/adapters/dropfolder/connector.py` and `__init__.py`: recursive walk, relative POSIX `name`, absolute `locator`, UTC `modified_at`, optional `Last-Modified` header, errors wrapped with `from err`
- [x] 2.4 Run the connector tests; confirm they pass

## 3. Ingest step

- [x] 3.1 Create `src/rag/core/corpus/ingest.py` with `object_key(document, version_no)` (source slug, extension rule) and `sha256_hex(data)`; unit-test both, including `CERT-In` becoming `certin` and an upper-case suffix becoming lower-case
- [x] 3.2 Add `Gate`, `GateRejection`, `ItemResult`, `IngestResult` (counts derived from items, `documents_without_file`)
- [x] 3.3 Tests for matching: exact name matches, case difference is unregistered, unmatched file is unregistered with no `document_id`, documents with no file are counted, empty registry makes every file unregistered
- [x] 3.4 Tests for change detection: first ingest writes `v1` and a version row, second run writes nothing and records `unchanged` events, in-place edit becomes `v2` with `v1` still readable, revert to earlier bytes becomes `v3`, empty file is stored
- [x] 3.5 Tests for crash recovery using a failing-store wrapper and a failing-registry subclass: put then crash then re-run adopts; conflicting object at the next key is `failed` and unchanged; `record_version` raising leaves the object and no row; `put_if_absent` raising records no version; `version_no` mismatch is `failed`
- [x] 3.6 Tests for the run: one unreadable file among three does not stop the run, exactly one event per candidate, event failure aborts with `RegistryError`, `documents` rows and `synced_at` untouched
- [x] 3.7 Tests for gates: default empty list stores non-PDF bytes, a rejecting gate blocks the write and records `failed` with the reason, gates run in order and stop at the first rejection
- [x] 3.8 Implement `ingest(registry, store, connector, gates=())` following design decision 1 until 3.3 to 3.7 pass
- [x] 3.9 Export the new names from `rag.core.corpus`
- [x] 3.10 Run a subset of the ingest tests on `S3ObjectStore` against the moto server and confirm the same outcomes

## 4. Config

- [x] 4.1 Tests in `tests/config/`: default `data/landing`, custom path, unknown key rejected, empty path rejected
- [x] 4.2 Add `IngestSettings` to `src/rag/config/models.py` (frozen, `extra="forbid"`, non-empty), `AppSettings.ingest` with a default, export from `rag.config`
- [x] 4.3 Add an `ingest:` block with `landing_dir: data/landing` to `config.yaml`; confirm a config without it still loads

## 5. CLI

- [x] 5.1 Tests with Typer's runner in `tests/cli/`: first ingest, second run no-op, edited file becomes `v2`, unregistered exits 0, missing registry hint and no file created, missing landing directory, a failed file exits 1, locked registry prints one line
- [x] 5.2 Add `corpus ingest` to `src/rag/cli/corpus.py` with `--config`, `--registry`, `--landing`; per-file lines and a summary line with the four counts and the documents-without-file count; `RegistryError`, `SourceError`, `ObjectStoreError` and `ConfigError` reported without a traceback
- [x] 5.3 Confirm `uv run rag corpus --help` lists `ingest`

## 6. Verification on the real landing folder

- [x] 6.1 In a scratch copy of the config (store root and registry path in a temp directory), run `rag corpus registry sync` then `rag corpus ingest` against `data/landing/`; record the counts and any unregistered names
- [x] 6.2 Run `rag corpus ingest` again and confirm `stored 0` and the object count unchanged
- [x] 6.3 Append a byte to a copy of one landed file in the scratch landing directory, run again, and confirm `v2` exists and `v1` still reads back the original bytes
- [x] 6.4 Kill-and-rerun check: write an object at the next key by hand without a registry row, run ingest, confirm adoption (same bytes) and the failure message (different bytes)

## 7. Docs and quality gates

- [x] 7.1 Add amendments to ADR-0003 and ADR-0004: `put_if_absent` (return value, local and S3 mechanisms, moto-only evidence), match by exact manifest filename, key source slug, adopt-or-fail rule; ADR statuses stay Proposed
- [x] 7.2 Tick P1.S3 in `PLAN.md` (checkbox only, no other edits)
- [x] 7.3 `uv run ruff check .`, `uv run pytest`, `uv run validate-agent-context` all pass
- [x] 7.4 `openspec validate p1-s3-ingest-drop-folder` passes and the task list matches what was built
