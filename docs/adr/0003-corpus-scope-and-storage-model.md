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
- **Raw bytes are immutable and content-addressed**: key `raw/<sha256>.<ext>`. Nothing is overwritten. A changed file is a new version.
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
- **Parquet registry instead of DuckDB.** Viable and more portable as a file, but loses SQL and dbt convenience. Open decision; leaning DuckDB (decide at P1.S6).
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
