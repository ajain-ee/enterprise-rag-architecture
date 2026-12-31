## Context

ADR-0003 (amended 2026-12-31) separates **intent** (`corpus/manifest.csv`, human-curated, validated by `ManifestRow`) from **state** (what was actually fetched and stored). State lives in a DuckDB registry. Raw object keys are readable and versioned (`raw/<source>/<document_id>/v<N>.<ext>`), so the registry, not the key, records which bytes each version holds. P1.S3 will ask it "what is the latest version of this document and what is its hash?" before deciding whether to store anything.

Today there is no registry code. `core/corpus/manifest.py` already provides `ManifestRow`, `load_manifest` and the issue model; `cli/corpus.py` has `manifest check`; `StoreSettings` shows the config-section pattern. The registry file is local, single-user and regenerable (manifest plus raw store), per ADR-0003.

## Goals / Non-Goals

**Goals:**
- A small, tested module that stores documents (intent), versions (state) and fetch events, and answers `latest_version`.
- Idempotent manifest sync that never loses history.
- Table and column names that dbt (P1.S8) can read as a source without renaming.
- Failures reported as `RegistryError`, not raw DuckDB exceptions.

**Non-Goals:**
- Hashing files, reading `data/landing/`, talking to the object store, or any ingest policy (S3).
- A registry port or second backend.
- Schema migrations or versioned schemas (the file is regenerable).
- Quarantine, lockfile, `corpus verify`, dbt models, SCD2 (S4, S7, S8 to S10).
- Concurrency beyond DuckDB's single-writer model.

## Decisions

**1. Concrete module, not a port.** `rag.core.corpus.registry.Registry` talks to DuckDB directly. A port with one adapter proves nothing and would freeze an interface before S3 and S7 have used it. Revisit when a second backend (for example Postgres in Phase 15) is real. DuckDB types do not escape: methods take and return frozen dataclasses, and `duckdb.Error` is wrapped in `RegistryError` with `from err`. Alternative: `RegistryStore` port now (matches the ports habit, but premature); rejected for now, per your decision.

**2. Three tables, with manifest-derived columns renamed.**

```
documents    document_id PK, title, issuer, filename, source_page_url, source_pdf_url,
             issue_date, effective_date, manifest_version, relation, relates_to,
             manifest_status, retrieved_on, terms_note, synced_at

versions     document_id, version_no, sha256, size_bytes, object_key, created_at
             PK (document_id, version_no)

fetch_events event_id PK, document_id NULL, locator, outcome, version_no NULL,
             sha256 NULL, detail NULL, occurred_at
```

The manifest's `version` and `status` become `manifest_version` and `manifest_status`. Reason: `versions.version_no` is the registry's own counter, and ADR-0003 says the *derived* status (P1.S10) is not the human-edited one. Two columns both called `status` would be a trap in dbt.

`fetch_events.document_id` is nullable because S3 reports files that match no manifest row (`unregistered`); those have no document. `outcome` is a `FetchOutcome` StrEnum in Python (`stored`, `unchanged`, `unregistered`, `failed`) kept in a plain `VARCHAR` column with no `CHECK`, so S4 can add `quarantined` without a schema change. `version_no`, `sha256` and `detail` are nullable because an `unregistered` or `failed` event has no version.

**3. Dates and times.** Manifest dates are `DATE`. Timestamps are `TIMESTAMP` holding UTC. Public methods take a `datetime` clock via constructor (`clock: Callable[[], datetime]`, default `datetime.now(UTC)`) so tests are deterministic. Alternative: `TIMESTAMPTZ` (needs ICU semantics and complicates dbt portability); rejected.

**4. `sync_manifest` is an upsert and never deletes.** For each `ManifestRow` it inserts a new `documents` row or updates an existing one when any intent column differs, and reports `added`, `updated`, `unchanged`. `synced_at` changes only when the row is added or updated, so a no-op sync is a true no-op. A document that disappears from the manifest stays in the registry (its versions are history) and is listed in `SyncReport.not_in_manifest`; the CLI prints the count. Deleting would erase evidence the registry exists to keep. The manifest is the authority on intent: sync overwrites intent columns, and nothing else writes them.

**5. `record_version` allocates `version_no` and trusts the caller on policy.** In one transaction it reads `max(version_no)` for the document, inserts `max + 1` (or 1), and returns a `VersionRecord`. It raises `UnknownDocument` if the `document_id` is not in `documents`. It does **not** decide whether bytes are new: comparing the incoming hash with `latest_version` and choosing to skip is ingest policy and belongs to S3. Keeping it dumb means the registry records facts, and a hash may legitimately reappear (v1 content, then v2, then v1 content again is a new v3). Alternative: reject a hash equal to the latest in the registry (a safety net, but it mixes policy into storage); rejected, S3 owns it.

**6. Hash format is enforced at both layers.** `record_version` and `record_fetch_event` require `sha256` to be 64 lowercase hex characters (`ValueError` otherwise), and the column has `CHECK (length(sha256) = 64)`. P1.S9 will add a dbt test for the same rule; belt and braces is deliberate because a wrong-length hash would silently break idempotency.

**7. Referential integrity: verify the FK, fall back to code.** Intended: `versions.document_id` references `documents`. DuckDB has known limitations around updating or deleting a parent row that has children, and `sync_manifest` updates `documents` rows. The first task is a spike test: sync, record a version, change the manifest, sync again. If it works with a real FK, keep it. If not, drop the FK and enforce it in `record_version` (`UnknownDocument`) inside the same transaction, and record that in this file. The spec requires the *behaviour* (a version cannot exist without a document), not the mechanism.

**8. Connection lifecycle.** `Registry(path)` opens the file (creating parent directories and the schema with `CREATE TABLE IF NOT EXISTS`), is a context manager, and closes on exit. `:memory:` is accepted for tests. Each CLI command opens and closes it. DuckDB allows one writer process; if the file is locked, the error is wrapped as `RegistryError("registry is locked by another process: <path>")`. This also protects the later dbt setup: dbt and the CLI must not hold the file at the same time.

**9. Errors.** `RegistryError` (base), `UnknownDocument(RegistryError)`. Unrecognised DuckDB errors become `RegistryError` with the original as `__cause__`; nothing is swallowed. Same stance as the `ObjectStore` port.

**10. Config.** `RegistrySettings(path: Path = Path("data/registry.duckdb"))`, frozen, `extra="forbid"`, on `AppSettings.registry` with a default so existing configs stay valid. No credentials, no URL: it is a local file. Alternative: reuse `StoreSettings`; rejected, the registry is not an object store.

**11. CLI.** `rag corpus registry sync` runs `load_manifest`; if there are issues it prints them (same format as `manifest check`) and exits 1 **without touching the registry file**. Otherwise it opens the registry (creating it), syncs, prints `added N, updated N, unchanged N` and a line for documents no longer in the manifest, exit 0. `rag corpus registry show` lists each document with its latest version number and the first 12 characters of the hash (`-` when it has no versions); if the file does not exist it prints a hint to run `sync`, exits 1, and does not create the file. `--manifest` and `--registry` options override the defaults, like `manifest check` does. Alternative: a single `registry init`; rejected because "create the file" and "load the manifest" are one idempotent action.

**12. Layout.** `core/corpus/registry.py`, exported from `rag.core.corpus`; CLI in the existing `cli/corpus.py` as a `registry_app`. Tests mirror the source tree.

## Risks / Trade-offs

- [DuckDB FK limitation on parent updates] → decision 7: spike first, fall back to code-enforced integrity; behaviour is specified either way.
- [Intent copy in `documents` goes stale if the CSV is edited and nobody syncs] → S3 must sync or check before ingesting; recorded as an open question for the S3 design.
- [Two copies of intent once dbt seeds the manifest in S8] → the registry's `documents` table and a dbt seed would both hold the manifest. Open question for S8: either dbt reads `documents` as a source and skips the seed, or the seed replaces the sync. Not decided here.
- [DuckDB file format changes between major versions] → pin the version in `uv.lock`; the file is regenerable from manifest and raw store, but version history is *not* recoverable from the manifest alone, so a lost registry means re-deriving versions from raw objects. Recorded in the ADR amendment; `corpus verify` (S7) is where that reconciliation will live.
- [Single writer] → acceptable for a single-user CLI; commands open and close the file; documented.
- [Registry is a new critical-path dependency of ingest] → accepted in the ADR amendment.
- [`fetch_events` grows on every run] → at 25 documents this is trivial; revisit only if it is not.

## Migration Plan

Additive. A new file `data/registry.duckdb` appears only after `registry sync`. Config defaults keep existing `config.yaml` files valid. Rollback removes the module, config section, dependency and the file; nothing else reads it yet.

## Open Questions

- Does the S3 ingest command call `sync_manifest` itself, or refuse to run when the manifest and registry differ? (Decide in the S3 design.)
- How does the dbt source in S8 relate to `documents` (see Risks)?
- Should `show` offer `--versions <document_id>` to list all versions? Cheap to add; leaving it out until S3 produces more than one version.

## Spike outcome (decision 7)

On duckdb 2.0.1: with a real `versions.document_id REFERENCES documents`, updating non-key columns (including `synced_at`) of a parent row that has a child version succeeds. The FK is kept; `record_version` still checks the document first so it can raise `UnknownDocument` instead of a constraint error.
