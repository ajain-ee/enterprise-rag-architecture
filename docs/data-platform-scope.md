# Data Platform Scope: Phases 1, 4, 5 (summary)

> Status: exploratory summary of the planning discussion (2026-12-30). Nothing here is
> approved or committed. `PLAN.md` still lists the original Phase 1 / 4 / 5; this document
> describes the proposed redistribution that would need a `PLAN.md` amendment and ADRs
> (human approval required, per `AGENTS.md`).
> Companion docs: `docs/architecture.md` (flow and ports), `docs/cloud-portability-map.md`
> (AWS / Azure / GCP equivalents and object-store findings).

## 1. Intent

Treat Phases 1, 4 and 5 as a **data-engineering track**, not as RAG tuning. The product is a
clean, versioned, governed source of chunk-ready data. RAG quality is a downstream consequence.
Learning goal: patterns that transfer to AWS, Azure or GCP, with local tools standing in for
managed services behind ports and open formats.

Phase order stays as in `PLAN.md`: P1, P2 naive RAG, P3 eval harness, P4, P5. Reason: P2 and P3
give the baseline, the failure diary and the measuring stick that P4 and P5 are judged against
(`rag compare naive bronze`, `rag compare bronze gold`). Renumbering was considered and rejected.

## 2. End-to-end workflow

```
 HUMAN INTENT                 MACHINE STATE                              DERIVED DATA
 ────────────                 ─────────────                              ────────────
 manifest.csv ───────────┐
 (what we want, status,  │
  supersedes, terms)     ▼
 SOURCES ──▶ CONNECTOR ──▶ GATES ──▶ RAW STORE ──▶ REGISTRY ──▶ dbt (P1) ──▶ PROFILE
 drop folder  discover()    PDF?      key=sha256   DuckDB       seed, stg,     pages,
 EDGAR API    fetch()       opens?    immutable    documents    tests,         scanned?
                            size?                  versions     SCD2 status
                            hash?                  fetch_events
                              │ fail                                            │
                              ▼                                                 ▼
                          QUARANTINE                                   PdfParser port (P4)
                          (reason code)                                pdfium / Docling / OCR
                                                                              │
                                                                              ▼
                                                  BRONZE  elements.parquet (1 row / element)
                                                                              │
                                                                  dbt (P5)    ▼
                                                  SILVER  header/footer removed, normalised
                                                                              │
                                                                              ▼
                                                  GOLD    section_path + status + effective_date
                                                                              │
                                              ┌───────────────────────────────┘
                                              ▼
                                  chunk (P6) ─▶ embed ─▶ Qdrant + FTS5 (P7) ─▶ query time

 Orchestration: CLI first; optional Dagster asset graph over the same steps.
 Lineage: version_id + parent_sha + produced_by(tool, config_hash) on every artifact.
```

### One document's life

```
1. You download "Master Direction X" in a browser -> data/landing/rbi/x.pdf
2. manifest.csv row: document_id, effective_date, relation=supersedes(prev), terms note
3. DropFolderConnector.discover() lists it; fetch() reads bytes
4. Gates: starts with %PDF, opens, >0 pages, size sane   (else -> quarantine + reason)
5. sha256 computed and compared with the registry's latest version; if new, stored once at raw/rbi/<document_id>/vN.pdf (never overwritten)
6. Registry: document row (logical), version row (N, this hash), fetch_event row (when/how)
7. dbt: stg_documents, tests (valid status, supersedes target exists), SCD2 snapshot
        -> previous version becomes status=superseded, this one active
8. Profile: pypdfium2 -> pages, scanned-page flags
9. (P4) parse -> bronze elements  (P5) clean -> silver -> gold
10. A new upload with a different hash = a new version; unchanged hash = nothing happens
```

## 3. Phase map

| Phase | Becomes | Deliverable | Tag |
|---|---|---|---|
| **P1** | Data platform foundation | Connectors, raw store, registry, dbt on registry, profile, optional orchestration | `v1-corpus` |
| P2 | Naive RAG (unchanged) | `rag ask` on pdfium text; failure diary | `v2-naive` |
| P3 | Eval harness (unchanged) | Golden set, Recall / MRR / NDCG, `rag compare`, frozen `naive` baseline | `v3-eval` |
| **P4** | Parsing only | `PdfParser` port, Docling, OCR route, `elements.parquet` | `v4-bronze` |
| **P5** | Text silver and gold only | Header/footer, normalisation, section path, gold, reindex | `v5-dbt` |

### Redistribution of Phase 5 and Phase 1 stories

| Original story | New home |
|---|---|
| P5.S1 dbt init, manifest seed | P1 |
| P5.S2 staging models | P1 (registry); `stg_elements` stays in P5 |
| P5.S5 tests | Split: registry tests in P1, text tests in P5 |
| P5.S8 SCD2 snapshot, status=active | P1 |
| P5.S9 incremental | Pattern in P1; applied to elements in P5 |
| P5.S3, S4, S6, S7, S10, S11 | P5 (S7 becomes a join to `dim_document`) |
| P1.S4 tables per doc | Moved to P4 (needs a layout model); P1 reports pages and scanned pages |
| P4.S3 sha-keyed parse cache | Shrinks to a registry query |

## 4. Proposed Phase 1 milestones

| | Content |
|---|---|
| 1A | Scope and contracts: manifest schema, URL and terms verification (human), ADRs |
| 1B | Landing and raw: `ObjectStore` and `SourceConnector` ports; DropFolder and EDGAR connectors; sniffing, retries, conditional GET, quarantine |
| 1C | Registry (DuckDB), lockfile, `corpus verify` |
| 1D | dbt on the registry: seed, staging, tests, SCD2, incremental, docs |
| 1E | Profile and quality gates with `pypdfium2`; `corpus stats` |
| 1F | Orchestration (CLI, then optional Dagster) and a dlt spike, each closed by an ADR |

Each milestone ends with a runnable command and its own commit, so work can stop at any point
with something coherent.

## 5. Patterns and practices

| Pattern | What it means here |
|---|---|
| Immutable, versioned raw | Key = source/document/version; sha256 lives in the registry; never overwrite; a changed file is a new version |
| Four identities | Source, Document, Version, Artifact are separate concepts |
| Intent vs state | Humans curate `manifest.csv`; machines write the registry and lockfile |
| Ports and adapters | `SourceConnector`, `ObjectStore`, `PdfParser` beside the existing four ports |
| Keys, not paths | Storage code uses object keys so S3 / ADLS / GCS is a config change |
| Idempotency | A second run changes nothing; conditional GET plus hash checks |
| Quarantine, not crash | Bad files go to a dead-letter area with a reason code |
| Quality gates at boundaries | raw, registry, bronze, silver and gold each have a stated gate |
| Data contracts | Schemas enforced by dbt tests before anything is indexed |
| SCD2 versioning | Status and effective dates derived from history, not hand-edited |
| Lineage everywhere | `version_id`, `parent_sha`, `produced_by` on every artifact |
| Build thin, then adopt | Hand-roll first (httpx fetch), then compare dlt / Dagster and record an ADR |
| Rule of two | Abstractions are proven against two different sources before they are trusted |
| Open formats and SQL | Parquet, dbt SQL, optional Iceberg / Delta: portable across clouds |

## 6. Challenges and how they are addressed

| Challenge | Where | Approach |
|---|---|---|
| Sources block automation (RBI WAF returned "Unauthorised Access" to a scripted request) | P1 | Manual drop folder; never evade blocking; record provenance |
| HTML error pages served as PDFs | P1 | `%PDF` magic-byte sniffing, content-type checks, quarantine |
| Sources change files in place | P1 | New hash = new version; silent overwrite is forbidden |
| Superseded vs amended documents | P1, P5 | `relation` and `effective_date` in manifest; SCD2 snapshot |
| Rate limits and politeness (EDGAR) | P1 | Declared `User-Agent`, request cap, caching, conditional GET |
| Scanned and mixed PDFs | P1, P4 | Per-page scanned detection in P1; OCR route in P4 |
| Tables, multi-column, reading order | P4 | Layout-aware parser; compare against the cheap heuristic |
| Bilingual / Indic text | P4 | Explicit extraction checks on real RBI samples |
| Repeating headers and footers, hyphenation, ligatures | P5 | Window functions and normalisation macros, with tests |
| Reproducibility and re-runs | All | Idempotent steps, hashes, config hashes, lockfile |
| Tracing a bad answer back to its page | P5 | Lineage columns and `dbt docs` |
| Portability across clouds | All | Ports, keys-not-paths, open formats, SQL |
| 16 GB RAM budget | All | Dagster optional; no object-store container required |

## 7. Why each tool

| Tool | Why | Alternatives considered | Evidence or caveat |
|---|---|---|---|
| **pypdfium2** | Permissive licence; strong text and render engine; covers page count, metadata and scanned detection | PyMuPDF, pypdf, pdfplumber | PyPI: PyMuPDF is AGPL-3.0 or commercial; pypdfium2 BSD/Apache; pypdf BSD. Start with one library behind `PdfParser`; add `pdfplumber` only if a table heuristic is needed |
| **Docling** | Layout, tables, reading order, OCR path; MIT | Marker, Unstructured, cloud OCR | Benchmark on real PDFs before committing (as `ai-tooling-landscape.md` says). Marker's model weights may carry separate terms: unverified |
| **DuckDB** | SQL and Parquet with no server; local warehouse stand-in | SQLite, Postgres | Maps to Athena, BigQuery, Synapse |
| **dbt-core + dbt-duckdb** | Portable SQL contract, tests, snapshots, incremental, lineage docs | Hand-written SQL scripts | Runs on every major warehouse |
| **httpx** | Already a dependency; retries and conditional GET | requests, aiohttp | Hand-rolled first on purpose |
| **dlt** | Extract/load with state and schema evolution | Airbyte, Singer | Spike to compare with hand-rolled; Airbyte needs Docker and is heavy for 16 GB |
| **Dagster** | Asset graph matches raw -> bronze -> silver -> gold; dbt integration | Airflow, Prefect | Optional and time-boxed; the CLI path must work alone |
| **Parquet** | Open columnar bronze/silver/gold format | CSV, JSONL | Readable by DuckDB and Spark |
| **Iceberg / Delta** | Time travel and table-level versioning | Plain Parquet | Optional spike only |
| **moto / SeaweedFS / Azurite** | S3-style and Azure-style checks without cloud accounts | MinIO, LocalStack | MinIO and LocalStack repos are archived (see `cloud-portability-map.md`) |
| **Qdrant, FTS5, Ollama** | Vector store, BM25, local models | See `PLAN.md` | Unchanged from the existing plan |

## 8. Sources and legal posture

This is risk orientation, not legal advice. Verify each site's terms yourself.

| Source | Access | Posture |
|---|---|---|
| EDGAR | Public JSON API and files, built for programmatic use | Declare a `User-Agent` with contact details; stay under the published fair-access rate (about 10 req/s) |
| RBI | Scripted request to `robots.txt` returned an "Unauthorised Access" WAF page | Manual download via browser into the drop folder; do not spoof or rotate to evade; read the site terms (I believe attribution and accurate reproduction are expected, unverified) |
| CERT-In | `robots.txt` URL returned a normal HTML page, so no machine-readable policy | Same as RBI: manual drop; read the terms |

Practices: record source URL, retrieval date, publisher and a terms note per document; do not
redistribute PDFs (commit the manifest and lockfile, ignore the files); be polite and cache.

## 9. Scope decisions so far

- Keep phase order and numbering.
- Sources for Phase 1: **drop folder and EDGAR** only. No mock enterprise server, SFTP or SharePoint emulator for now.
- PDF library: `pypdfium2` behind a port; drop PyMuPDF; `pypdf` not needed.
- Object store: local filesystem adapter plus moto-based contract tests; no MinIO or LocalStack.

## 10. Open decisions

1. Registry in DuckDB versus Parquet plus CSV (leaning DuckDB).
2. One OpenSpec change per milestone versus an umbrella change (leaning per milestone).
3. Dagster and dlt spikes inside Phase 1 (milestone 1F), or after dbt is in place.
4. Whether `data/` PDFs are ignored by git (leaning yes) and where the lockfile lives.
5. ADRs are drafted as Proposed: 0003 (corpus scope and storage model), 0004 (ingestion ports and PDF library), 0005 (phase redistribution). Keep ADRs few; merge related decisions.
6. Manual check of candidate RBI and CERT-In URLs in a browser (needs a human).

## 11. Risks

- Phase 1 is roughly three times its original size; milestone-by-milestone commits keep it stoppable.
- `AGENTS.md` says not to skip ahead to later-phase tools; this is a deliberate, approved-by-human amendment and must be recorded in an ADR.
- Local emulators differ from real cloud services in edge cases (consistency, permissions, eventing); a green local run is evidence about our logic, not about the cloud.
- Tool facts here (licences, maintenance status) were checked on 2026-12-30 and will age.
