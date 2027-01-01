# ADR-0003: Corpus scope and storage model

- Status: Proposed
- Phase: 1 — Data Platform Foundation
- Date: 2026-12-30
- Changes: none yet (one OpenSpec change per Phase 1 story)
- Merges the earlier drafts "Corpus scope" and "Immutable raw store and registry".

## Context
The use case is a regulatory copilot over RBI / CERT-In circulars (Track A) and SEC 10-K filings (Track B). The goal is a corpus that anyone can rebuild, with every derived artifact traceable to its source bytes. Regulatory documents are revised, amended and superseded, and sources sometimes replace files in place, so a flat folder of PDFs plus a CSV cannot express the history.

Two facts from planning shape scope:
- Automated RBI download may not be possible or appropriate (access probe below).
- A connector abstraction designed against one source is a guess.

### Access probe (2026-12-30, honest User-Agent with contact details, no evasion)

| Target | Result |
|---|---|
| `rbi.org.in/robots.txt` | HTTP 418 / "Unauthorised Access" page |
| RBI Master Directions HTML page (`www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11566`) | HTTP 200, real HTML (~900 KB) |
| RBI PDF linked from that page (`rbidocs.rbi.org.in/.../MD18KYC...PDF`) | **HTTP 200, `text/html`**: a bot-defence challenge page (TSPD script), not a PDF |
| CERT-In Directions PDF (`www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf`) | HTTP 200, `application/pdf`, valid 8-page PDF (435 KB) |
| CERT-In `robots.txt` URL | Ordinary HTML page; no machine-readable crawl policy |
| EDGAR `data.sec.gov/submissions/CIK0000320193.json` | HTTP 200, JSON |

Site terms read on 2026-12-30:
- **RBI** (`/Scripts/Disclaimer.aspx`, Copyright Policy): material may be reproduced *accurately and without modification*, with acknowledgement of RBI as the source; this does not cover third-party copyright material; reproduction does not imply RBI endorsement.
- **CERT-In** (`s2cMainServlet?pageid=TERMSOFUSE`): a short terms page about external links and liability; it states no reuse licence either way.

Takeaways: RBI's PDFs are not scriptable (and a `200` with `text/html` is exactly the failure that `%PDF` sniffing and quarantine must catch); CERT-In PDFs and EDGAR are fetchable with an honest client. RBI listing pages are readable, so manifest research can use them manually.

## Decision

**Scope**
- **Track A first**: 25 RBI and CERT-In documents, including superseded pairs, chosen by hand (P1.S1). The list and links are in `docs/corpus-download-guide.md`.
- **Two source shapes in Phase 1**: a **manual drop folder** (documents downloaded in a browser) and the **EDGAR API**. EDGAR is pulled forward from Track B only far enough to prove the connector port.
- **No access-control evasion.** We do not spoof a browser User-Agent or rotate addresses to get past blocking. Blocked sources go through the drop folder.
- **Provenance per document**: source URL, retrieval date, publisher, and a note on the site's terms.
- **Redistribution**: the manifest and lockfile are committed; the PDFs are not.
- **EDGAR etiquette**: a declared User-Agent with contact details and a request rate below the published fair-access limit.

**Storage model**
- **Raw bytes are immutable**: nothing is overwritten; a changed file is a new version. *Key scheme superseded by the 2026-12-31 amendment below (was `raw/<sha256>.<ext>`).*
- **Four identities**: Source (where it came from), Document (logical identity), Version (one published state, identified by hash), Artifact (raw bytes and anything derived).
- **Intent versus state.** `corpus/manifest.csv` is human-curated intent (what we want, status, `supersedes`, effective date, terms note), committed and kept apart from the git-ignored `data/` tree, and validated at load by a typed `ManifestRow` model (P1.S1b). The **registry** (DuckDB: documents, versions, fetch events) and a lockfile are machine-recorded fact.
- **Manifest columns** include: source, document_id, version, effective_date, relation (`supersedes` | `amends` | `withdrawn`), status (`active` | `superseded` | `withdrawn` | `restricted`; `withdrawn` added 2026-12-31 after RBI's KYC Master Direction page showed a Withdrawn watermark with no replacement in the corpus), provenance, terms note.
- **Medallion layers**: raw, bronze, silver, gold (Parquet from Phase 4), each with a stated quality gate. Every artifact carries `version_id`, `parent_sha` and `produced_by` (tool, config hash).
- **Failures go to quarantine** with a reason code; the run continues.
- **Status is derived**, not edited: a dbt SCD2 snapshot over versions sets `status=active` (P1.S10).

## Alternatives considered
- **RBI/CERT-In scraping with a browser-like client.** Rejected: circumvents an access control and is fragile.
- **Single source (drop folder only).** Rejected: no proof that the connector port generalises.
- **Mock enterprise server, SFTP or SharePoint emulation.** Deferred, not rejected.
- **Mutable folder tree `active/ superseded/ restricted/`** as in the original plan. Moving files to change status breaks immutability and loses history; status becomes a column.
- **CSV manifest only.** No machine state, no history, no SQL.
- **Parquet registry instead of DuckDB.** Viable and more portable as a file, but loses SQL and dbt convenience. Open decision; leaning DuckDB (decide at P1.S2b).
- **A lakehouse table format now (Iceberg / Delta).** Deferred to an optional spike.

## Consequences
- Easier: legitimate by construction, idempotent re-runs, tamper detection, versioned history, lineage to the page level, a clean dbt source, and two very different sources testing the connector port.
- Harder: Track A ingestion is manual; the HTTP connector teaches less than hoped; Track B work arrives earlier than planned; more moving parts than a downloader; the registry file needs a git policy (leaning: ignore, regenerate from manifest and raw).
- `data/raw/{active,superseded,restricted}/` from the original P1.S2 is replaced by hash-keyed storage plus a status column.
- Legal points are risk orientation, not legal advice.

## Evidence to accept
- 25 manifest rows with provenance and a terms note each; at least one superseded pair with `relation=supersedes` populated.
- A second ingest run stores nothing and writes no new versions.
- An edited raw file is flagged by `corpus verify`.
- A document replaced in place produces a new version, and the old one becomes `superseded` through the snapshot.
- Any gold row can be joined back to a raw hash.
- One EDGAR filing fetched through the same port as the drop folder.

## Amendment: readable versioned keys, hash in the registry (2026-12-31)
Taken while exploring P1.S3. The ADR status stays **Proposed**. This replaces the "content-addressed key" line in Storage model, the `raw/<sha256>` examples in ADR-0004, and the S2 sentence "keys are content hashes".

- **Decision.** The raw object key is human-readable and versioned: `raw/<source>/<document_id>/v<N>.<ext>` (leaning; the exact form is fixed in the P1.S3 design). The **sha256 is the registry's job**: each `versions` row holds `document_id`, `version_no`, `sha256`, size, object key and fetch time.
- **Idempotency** moves from `store.exists(hash key)` to a registry lookup: hash the incoming bytes, compare with the latest version of that document. Same hash: no put, no new version. Different hash: `v<N+1>`, `v<N>` stays readable.
- **Order of stories.** The registry must exist before the first ingest, so the old P1.S6 is pulled forward as **P1.S2b**. P1.S7 `corpus verify` now also reconciles both ways (registry row without object, object without registry row).
- **Why.** Readable bucket layout, prefix permissions and lifecycle rules by source, and the layout most enterprise data lakes use. The hash is still computed and recorded; it is just not the name.
- **Ingest is matched to the manifest** (leaning): a landed file with no manifest row is reported as unregistered and not stored, because the key needs a `document_id`. Alternative: key by source locator and join to the manifest later. Settle in the P1.S3 design.

### What this costs (accepted)
- **Immutability becomes a discipline, not a property of the key.** A content-hash key cannot be overwritten with different bytes; a versioned key can, if ingest has a bug. Ingest must never `put` to an existing key. **Decided:** a conditional create, `put_if_absent` (S3 `If-None-Match`, local `O_EXCL`), is added to the `ObjectStore` port as the first task of the P1.S3 change, since S3 is its only user. It runs against both backends in the shared contract suite.
- **Two places must agree** (object and registry). `corpus verify` (P1.S7) is now the reconciliation step, not only a tamper check. The committed lockfile is the independent record of expected hashes.
- **No free dedup.** Two documents with identical bytes are stored twice.
- **The registry is in the critical path** of ingest, so DuckDB is chosen earlier (P1.S2b). **Decided:** the registry is a concrete module in `core/corpus/`, not a port; a port is added only when a second backend is needed. The database file is `data/registry.duckdb`, git-ignored and regenerable from the manifest and the raw store.
- **S3's evidence no longer comes from the store alone.** "Second run stores nothing" is shown by the registry plus the ingest report.

### Decided at P1.S2b (2026-12-31)
- **DuckDB is decided** (was "leaning"). `duckdb` is a runtime dependency: embedded and local, not cloud-only.
- **Tables:** `documents` (manifest intent, one row per `document_id`), `versions` (`document_id`, `version_no`, `sha256`, `size_bytes`, `object_key`, `created_at`) and `fetch_events` (outcome, locator, optional document/version/hash). The manifest's `version` and `status` are stored as `manifest_version` and `manifest_status`, so they cannot be confused with the registry's own `version_no` or the status derived later (P1.S10).
- **FK spike:** on duckdb 2.0.1 a real `versions -> documents` foreign key survives updates to non-key columns of a parent row, so the FK is kept.
- **Not recoverable from the manifest alone:** the manifest restores `documents`, but version history exists only in the registry and the raw objects. A lost registry means re-deriving versions from raw objects (P1.S7 `corpus verify`).

### Decided at P1.S2c (2026-12-31): schema migrations with Alembic
- **Decision.** Registry schema changes are Alembic revisions, hand-written SQL (no autogenerate, no ORM models), packaged in `src/rag/core/corpus/migrations/`. Revision `0001` is the P1.S2b schema. This replaces `CREATE TABLE IF NOT EXISTS`, which cannot change an existing table.
- **Why now.** `versions` and `fetch_events` are not regenerable, so after S3 a schema change must not mean deleting the file.
- **Behaviour.** The registry upgrades to the latest revision on open; S2b files are adopted by stamping `0001`; a populated file is copied to `<name>.bak-<revision>` before a pending revision is applied; a revision newer than the code is refused.
- **Dependencies.** `alembic`, `sqlalchemy` and `duckdb-engine` are runtime dependencies (the CLI migrates on open). All are embedded and local, not cloud-only. SQLAlchemy stays inside the migration step; `Registry` still queries DuckDB directly.
- **Alternatives considered.** A hand-rolled `schema_version` table with an ordered SQL list (no dependency, smaller); dbmate or yoyo (lighter tools). Alembic was chosen by the user as the industry-standard tool.
- **Consequence for dbt (P1.S8).** The file also holds `alembic_version`; dbt sources must ignore it.

### Fallback
If registry-authoritative identity proves fragile, the hybrid `raw/<source>/<document_id>/<sha256>.<ext>` restores never-overwrite for free while keeping the readable prefix.

### Alternatives considered
- **Hash as key** (the original decision). Cheapest for S3 and removes the drift risk, but unreadable keys and no prefix-based grouping. Not wrong; reversed for enterprise familiarity and browsability.
- **Hash in object metadata or the S3 checksum field.** Rejected: the port is bytes-only, and local filesystem has no metadata, so the contract would differ per backend.
- **Re-hash the stored object on every run.** Works with the current port but downloads everything per run.

## Amendment: P1.S3 ingest decisions (2027-01-01)
Decisions taken while implementing `p1-s3-ingest-drop-folder`. The ADR status stays **Proposed**. They settle the open points in the 2026-12-31 key-scheme amendment.

- **Key.** `raw/<source>/<document_id>/v<N>.<ext>`. `<source>` is the issuer lowercased with non-alphanumerics removed (`rbi`, `certin`); `<ext>` is the manifest `filename` suffix, lowercased, not sniffed.
- **Match rule.** A landed file is matched to a registry document when its path relative to the landing directory equals the manifest `filename` exactly (case-sensitive, no fuzzy rule). A file with no match is reported as `unregistered` and not stored. Manifest documents with no file are counted, not an error.
- **Ordering.** Bytes first, registry row last. The row is the commit point, so a crash leaves at worst an unrecorded object, never a row pointing at nothing.
- **Interrupted runs heal.** If the next key already holds an object, ingest hashes it: equal bytes are adopted (version recorded, no write), different bytes fail the file and the object is never overwritten. A leftover with different bytes blocks that file until it is deleted by hand; the failure message says so. `corpus verify` (P1.S7) will list such objects.
- **Every candidate gets exactly one fetch event**, including `unchanged`. Versions describe what exists; events describe what happened.
- **Gates seam.** The ingest step takes an ordered list of gate callables, empty in S3. P1.S4 fills it and adds the quarantine outcome.
- **Evidence.** The real 25-file landing folder was ingested into a scratch store: 25 stored, a second run stored nothing, an in-place edit became `v2` with `v1` byte-identical to the original, a conflicting orphan failed untouched, a matching orphan was adopted.
