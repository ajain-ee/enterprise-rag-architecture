# ADR-0004: Immutable raw store and registry as source of truth

- Status: Proposed
- Phase: 1 — Data Platform Foundation
- Date: 2026-12-30
- Changes: none yet

## Context
The goal is a corpus that anyone can rebuild, with every derived artifact traceable to its source bytes. Regulatory documents are revised, amended and superseded, and sources sometimes replace files in place. A flat folder of PDFs plus a CSV cannot express that.

## Decision
- **Raw bytes are immutable and content-addressed**: key `raw/<sha256>.<ext>`. Nothing is overwritten. A changed file is a new version.
- **Four identities**: Source (where it came from), Document (logical identity), Version (one published state, identified by hash), Artifact (raw bytes and anything derived).
- **Intent versus state.** `corpus/manifest.csv` is human-curated intent (what we want, status, `supersedes`, effective date, terms note). The **registry** (DuckDB: documents, versions, fetch events) and a lockfile are machine-recorded fact.
- **Manifest location**: `corpus/manifest.csv`, committed, kept apart from the git-ignored `data/` tree. Validated at load by a typed `ManifestRow` model (P1.S1b).
- **Manifest columns** include: source, document_id, version, effective_date, relation (`supersedes` | `amends` | `withdrawn`), status (`active` | `superseded` | `restricted`), provenance, terms note.
- **Medallion layers**: raw, bronze, silver, gold (Parquet from Phase 4), each with a stated quality gate. Every artifact carries `version_id`, `parent_sha` and `produced_by` (tool, config hash).
- **Failures go to quarantine** with a reason code; the run continues.
- **Status is derived**, not edited: a dbt SCD2 snapshot over versions sets `status=active` (P1.S10).

## Alternatives considered
- **Mutable folder tree `active/ superseded/ restricted/`** as in the original plan. Moving files to change status breaks immutability and loses history; status becomes a column instead.
- **CSV manifest only.** No machine state, no history, no SQL.
- **Parquet registry instead of DuckDB.** Viable and more portable as a file, but loses SQL and dbt convenience. Open decision; leaning DuckDB.
- **A full lakehouse table format now (Iceberg / Delta).** Deferred to an optional spike.

## Consequences
- Easier: idempotent re-runs, tamper detection, versioned history, lineage to the page level, and a clean dbt source.
- Harder: more moving parts than a downloader; the registry file needs a git policy (ignore, regenerate from manifest and raw), still to decide.
- `data/raw/{active,superseded,restricted}/` from the original P1.S2 is replaced by hash-keyed storage plus a status column.

## Evidence to accept
- A second ingest run stores nothing and writes no new versions.
- An edited raw file is flagged by `corpus verify`.
- A document replaced in place produces a new version, and the old one becomes `superseded` through the snapshot.
- Any gold row can be joined back to a raw hash.
