# Target Architecture

> Status: exploratory reference (not an ADR, not a commitment). Captures the target shape
> discussed while planning the Phase 1 / 4 / 5 data-engineering split. Phases 8 and 9 are not
> shown. Where this conflicts with `PLAN.md` or an ADR, those win until amended.
> Cloud equivalents for every box live in `docs/cloud-portability-map.md`.

## 1. End-to-end flow

```
╔═══════════════════════════ INGEST TIME (data engineering) ═══════════════════════════╗
║                                                                                      ║
║  SOURCES            CONNECTORS (port)        LANDING/RAW              REGISTRY       ║
║  ───────            ─────────────────        ───────────              ────────       ║
║  RBI/CERT-In  ┐     DropFolderConnector ┐                                            ║
║  (manual      │     EdgarConnector      ├──▶ gates ──▶ ObjectStore ──▶ DuckDB:       ║
║   download)   ├──▶  HttpConnector       │   (%PDF,     raw/<sha256>    documents     ║
║  EDGAR API    │     (where permitted)   ┘    size,     immutable       versions      ║
║  later: S3,   ┘          │                   hash)         │          fetch_events   ║
║  SharePoint              │              fail ▼             │              │          ║
║                          │            QUARANTINE           │              ▼          ║
║                          │            (reason code)        │        dbt (P1): seed   ║
║                          ▼                                 │        manifest, stg,   ║
║              manifest.csv (human intent) ──────────────────┘        tests, SCD2      ║
║                                                                     status=active    ║
║                                                                          │           ║
║  ┌───────────────────────────────────────────────────────────────────────┘           ║
║  ▼                                                                                   ║
║  PROFILE (P1)           BRONZE (P4)               SILVER (P5)          GOLD (P5)     ║
║  pypdfium2: pages,      PdfParser port:           dbt + DuckDB:        dbt + DuckDB: ║
║  scanned detection ───▶ pdfium / Docling / OCR ─▶ header/footer, ────▶ section path, ║
║                         elements.parquet          normalise, tests     metadata join ║
║                         (doc, page, order,                             chunk-ready   ║
║                          type, text, table_md)                                       ║
║                                                                                      ║
║  Orchestration (P1F): CLI first, then Dagster asset graph over all of the above      ║
║  Lineage: every artifact carries version_id, parent_sha, produced_by(tool, config)   ║
╚══════════════════════════════════════════╤═══════════════════════════════════════════╝
                                           │ gold
╔══════════════════════ INDEX TIME (retrieval engineering) ═══════════════════════════╗
║   CHUNK (P6)  ──▶  EMBED (bge-m3 via Embedder port)  ──▶  Qdrant (dense, payload)    ║
║   token/structure   contextual headers, parent-child      SQLite FTS5 (BM25, P7)     ║
╚══════════════════════════════════════════╤═══════════════════════════════════════════╝
                                           │
╔══════════════════════════ QUERY TIME (application) ═════════════════════════════════╗
║  question ─▶ retrieve (dense + BM25, RRF, filter status=active) ─▶ rerank (port)    ║
║           ─▶ prompt ─▶ LLMClient (Ollama) ─▶ grounded answer + citations (P10)      ║
║           ─▶ corrective/agentic loops (P11), guardrails (P12)                       ║
╚══════════════════════════════════════════╤═══════════════════════════════════════════╝
                                           │
        ═════ CROSS-CUTTING ═════   telemetry results/calls.jsonl · eval results/runs.jsonl
        (P0, P3)                    golden set + Recall/MRR/NDCG · `rag compare a b`
```

## 2. Ports (adapter pattern)

| Port | Status | Local adapter | Cloud swap |
|---|---|---|---|
| `LLMClient` | Exists | Ollama | Bedrock, Azure OpenAI, Vertex |
| `Embedder` | Exists | Ollama bge-m3 | Titan, Azure OpenAI embeddings |
| `VectorStore` | P2 | Qdrant local | OpenSearch, Azure AI Search |
| `Reranker` | Later | TBD | Hosted rerank APIs |
| `SourceConnector` | Proposed (P1) | DropFolder, EDGAR, HTTP | AppFlow, Data Factory, etc. |
| `ObjectStore` | Proposed (P1) | Local filesystem | S3, ADLS, GCS |
| `PdfParser` | Proposed (P1 adapter, P4 expanded) | pypdfium2, Docling | Textract, Document Intelligence, Document AI |

Each proposed port needs an ADR, and `AGENTS.md` (which lists four ports) would need a matching update.

## 3. Tool roles

| Tool | Role | Phase |
|---|---|---|
| uv, Typer, Pydantic, pytest | Env, CLI, config, tests | P0 |
| httpx | HTTP with retries, conditional GET (hand-rolled first) | P1 |
| hashlib (sha256) | Content addressing, integrity | P1 |
| DuckDB | Registry store and local warehouse | P1+ |
| dbt-core + dbt-duckdb | Transforms, tests, SCD2 snapshots, incremental, lineage docs | P1 (registry), P5 (text) |
| pypdfium2 | Page counts, scanned detection, naive text | P1, P2 |
| dlt | Alternative extract/load; compare with hand-rolled, then ADR | P1 spike |
| Dagster | Asset-graph orchestration (optional, time-boxed; CLI path must work alone) | P1 |
| Docling | Layout, tables, reading order, OCR path | P4 |
| Parquet (pyarrow) | Bronze / silver / gold storage format | P4+ |
| Iceberg / Delta | Table-level versioning and time travel (optional spike) | Later |
| Qdrant | Dense vector store, payload filters | P2, P7 |
| SQLite FTS5 | BM25 keyword search | P7 |
| Ollama (qwen3.5:4b, bge-m3) | Local generation and embeddings | P0+ |
| DeepEval / RAGAS | LLM-judged answer metrics | P10+ |
| Hand-written metrics | Recall@k, MRR, NDCG | P3 |
| Spark | Scale-out parse and benchmark (optional) | P14 |

## 4. Data contracts at each boundary

```
raw       immutable bytes, key = sha256            gate: is PDF, opens, has pages, hash matches
registry  document -> version -> artifact, effective_date, relation (supersedes|amends|withdrawn)
                                                   gate: dbt tests (valid status, supersedes target exists)
bronze    1 row per element: version_id, page, order, element_type, text, table_md, parser, config_hash
silver    cleaned text, headers/footers flagged, normalised    gate: token-length test, not_null
gold      chunk-ready rows + section_path + status + effective_date
                                                   gate: only status=active passes to the index
```

Every layer carries `version_id` and `parent_sha`, so a bad chunk traces back to its PDF page
and a changed source triggers re-processing of only what changed.

## 5. Ownership lens (enterprise roles)

```
Platform / data engineers:   connectors, raw store, registry, orchestration, dbt, quality gates
Parsing / ML engineers:      PdfParser, OCR, layout
Retrieval engineers:         chunking, embeddings, hybrid search, rerank, eval
Application engineers:       prompts, generation, guardrails, CLI/API
```

## 6. Deliberately out of scope for now

- Streaming / event-driven ingestion.
- Multi-tenant access control (Phase 12).
- Spark (Phase 14): DuckDB handles this corpus size; the point of P14 is to find where that stops being true.
- Managed cloud services (Phase 15).

## Related

- `docs/cloud-portability-map.md`
- `docs/adr/0001-local-first-with-provider-ports.md`
- `PLAN.md`
