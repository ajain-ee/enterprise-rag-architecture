## 1. Dependencies, repo hygiene and the FK spike

- [x] 1.1 `uv add duckdb`; confirm `uv.lock` updates and records the pinned version
- [x] 1.2 Add `data/registry.duckdb` and `data/registry.duckdb.wal` to `.gitignore`; confirm `git status` ignores a file created there
- [x] 1.3 Spike test (design decision 7): in a scratch DuckDB, create `documents` and `versions` with a real FK, upsert a document, insert a version, upsert the same document with a changed column. Record the outcome in `design.md` and keep the FK or fall back to the `record_version` check

## 2. Registry module

- [x] 2.1 Create `src/rag/core/corpus/registry.py` with `RegistryError`, `UnknownDocument`, `FetchOutcome`, frozen dataclasses `DocumentRecord`, `VersionRecord`, `FetchEvent`, `SyncReport`
- [x] 2.2 `Registry(path, clock=...)`: create parent directory, open the file, create the three tables if missing, context manager, `:memory:` support
- [x] 2.3 `sync_manifest(rows)`: insert new, update changed (`manifest_version` / `manifest_status` naming), leave identical untouched, return `SyncReport` including `not_in_manifest`; never delete
- [x] 2.4 `record_version`, `latest_version`, `versions`: transactional `version_no` allocation, `UnknownDocument`, 64-lowercase-hex validation plus the column `CHECK`
- [x] 2.5 `record_fetch_event` and an events reader; accept an event with no `document_id`
- [x] 2.6 `list_documents()` returning `DocumentRecord`s ordered by `document_id`
- [x] 2.7 Wrap `duckdb.Error` in `RegistryError` with `from err`; map the lock failure to a message containing the path and `locked`
- [x] 2.8 Export the new names from `rag.core.corpus`

## 3. Config

- [x] 3.1 Add `RegistrySettings` (`path`, default `data/registry.duckdb`, non-empty, frozen, `extra="forbid"`) to `src/rag/config/models.py`, add `AppSettings.registry` with a default, export from `rag.config`
- [x] 3.2 Add a `registry:` block to `config.yaml`; confirm an old config without it still loads

## 4. CLI

- [x] 4.1 Add `registry_app` under `corpus_app` in `src/rag/cli/corpus.py` with `sync` (`--manifest`, `--registry`) and `show` (`--registry`)
- [x] 4.2 `sync`: validate with `load_manifest` first; on any issue print in the `manifest check` format, exit 1, do not open the registry; otherwise sync and print `added/updated/unchanged` plus the not-in-manifest line when above zero
- [x] 4.3 `show`: missing file prints the hint and exits 1 without creating it; otherwise one line per document with latest version and 12-character hash prefix; `RegistryError` printed as one line, no traceback, exit 1
- [x] 4.4 Confirm `uv run rag corpus registry --help` lists both commands

## 5. Tests

- [x] 5.1 `tests/core/corpus/test_registry_schema.py`: first open creates directory, file and tables; reopen keeps data; context manager closes; `:memory:` works
- [x] 5.2 `tests/core/corpus/test_registry_sync.py`: committed manifest loads 25 rows; second sync is a no-op with unchanged `synced_at`; edited status updates one row; removed row is reported and its version survives
- [x] 5.3 `tests/core/corpus/test_registry_versions.py`: numbering 1, 2; per-document numbering; repeated hash accepted; unknown document rejected with nothing written; short and uppercase hashes rejected; `latest_version` is `None` / latest / equals the recorded record; fixed clock
- [x] 5.4 `tests/core/corpus/test_registry_events.py`: unregistered event without `document_id`; stored event with version and hash; bad hash rejected
- [x] 5.5 `tests/core/corpus/test_registry_errors.py`: second process holding the file gives `RegistryError` with `locked`, path and `__cause__`; a non-DuckDB file gives `RegistryError` with `__cause__`
- [x] 5.6 `tests/config/test_registry_settings.py`: default path, custom path, unknown key, empty path, old config without the section
- [x] 5.7 `tests/cli/test_corpus_registry_command.py` with `CliRunner` and `tmp_path`: first sync reports 25 added; second reports 25 unchanged; invalid manifest exits 1 and creates no file; removed row line; `show` with `-` entries, with a recorded version, with no file (hint, no file created), with a locked file

## 6. Docs and verification

- [x] 6.1 Amend ADR-0003: DuckDB decided at P1.S2b; table layout and the `manifest_*` column naming; the FK-spike outcome; note that version history is not recoverable from the manifest alone. Record `duckdb` as a runtime dependency (not cloud-only)
- [x] 6.2 Add a short "Registry" section to `corpus/README.md` or `docs/` describing the tables and the two commands
- [x] 6.3 Run `uv run ruff check .`, `uv run pytest` and `uv run validate-agent-context`; run `uv run rag corpus registry sync` twice and `show` on the real manifest and record the observed output
