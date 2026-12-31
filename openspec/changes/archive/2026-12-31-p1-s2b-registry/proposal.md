## Why

ADR-0003 (amended 2026-12-31) moved the sha256 out of the raw object key and into a registry: raw objects get readable versioned keys (`raw/<source>/<document_id>/v<N>.<ext>`), and the registry is the only place that says which bytes a version holds. That makes the registry a prerequisite of P1.S3, because "has this file already been stored?" is now a registry lookup, not `store.exists(<hash>)`. The old P1.S6 therefore moves ahead as P1.S2b. Building it first, on its own, also keeps S3 small: S3 can focus on connector and ingest logic against a registry that is already tested.

## What Changes

- Add a concrete registry module in `core/corpus/` backed by DuckDB (not a port; a port is added when a second backend is needed). The database file is `data/registry.duckdb`, git-ignored and regenerable from the manifest and the raw store.
- Three tables: `documents` (manifest intent, one row per `document_id`), `versions` (one row per stored state: `document_id`, `version_no`, `sha256`, size, object key, creation time) and `fetch_events` (one row per ingest observation: outcome, locator, time).
- API the next stories need: `sync_manifest(rows)` (idempotent upsert, never deletes), `record_version(...)` (allocates the next `version_no` inside a transaction), `latest_version(document_id)`, `versions(document_id)`, `record_fetch_event(...)`, `list_documents()`.
- Add `rag corpus registry sync` (create the file if needed, load the validated manifest, print added / updated / unchanged) and `rag corpus registry show` (documents with their latest version).
- Add a `registry` section to the config (`path`, default `data/registry.duckdb`), validated at load.
- Add `duckdb` as a runtime dependency; add `data/registry.duckdb*` to `.gitignore`.
- Record in the ADR-0003 amendment that DuckDB is now decided (it was "leaning, decide at P1.S2b").

Not in this change: hashing or reading any file, the connector, the ingest step, `put_if_absent` (first task of P1.S3), quarantine outcomes (P1.S4), the lockfile and `corpus verify` (P1.S7), dbt (P1.S8 onward), and schema migrations (the file is regenerable).

## Capabilities

### New Capabilities
- `corpus-registry`: the registry contract: tables and constraints, manifest sync semantics, version numbering, latest-version lookup, fetch events, and error behaviour.

### Modified Capabilities
- `config-loader`: settings gain a `registry` section with a validated `path`.
- `cli`: the `corpus` group gains `registry sync` and `registry show`.

## Impact

- New code: `src/rag/core/corpus/registry.py` (exported from `rag.core.corpus`), `src/rag/cli/corpus.py` gains a `registry` sub-app; `src/rag/config/models.py` and `__init__.py` gain `RegistrySettings`. New tests under `tests/core/corpus/`, `tests/config/` and `tests/cli/`.
- Dependencies: `duckdb` (runtime). It is embedded and local, not cloud-only.
- Config and repo: `config.yaml`, `.gitignore`. Docs: ADR-0003 amendment (decision recorded).
- Later steps: S3 reads `latest_version` and writes versions and fetch events; S7 re-hashes stored objects against `versions.sha256`; S8 onward points dbt at the same file.
