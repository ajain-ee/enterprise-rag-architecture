# Enterprise RAG — Learning Roadmap

Source blueprint: `Enterprise_Local_OpenSource_RAG_Blueprint.pdf`
Use case: **Regulatory & Compliance Copilot** over real RBI / CERT-In circulars (Track A) and SEC 10-K filings (Track B).
Runs 100% local (M2 Pro, 16 GB). Cloud-portable through 4 ports: `LLMClient`, `Embedder`, `VectorStore`, `Reranker`.

---

## How we work

**Each phase** = one learning goal → one demoable deliverable → a git tag.

| When | What happens |
|---|---|
| Phase start | Read the goal, meet the tools. Write the phase's ADRs as **Proposed** (the decision + the alternatives + what evidence would prove it). |
| Each story | 1 small change → 1 commit. Story card: **Problem → Why this fix → Change → When to use / when it backfires → Done when**. I scaffold, you write the decision code. |
| Phase end | Run eval, compare against previous tag, flip ADRs to **Accepted / Superseded** with the numbers, write `docs/phases/PN-report.md`, tag `vN-<name>`. |

Commit convention: `feat(P3.S2): add Recall@k metric`
Progress board: the checkboxes below. Every metric lives in `results/runs.jsonl`, compared with `rag compare <run_a> <run_b>`.

---

## Phase 0 — Lab Foundations
**Learning goal:** A reproducible project where every model sits behind a port and can be swapped through config.
**Deliverable:** `rag doctor` prints a green or red status for each component.

| Tool | Capability used | Why |
|---|---|---|
| uv | Python env, lockfile, `uv run` | Fast, reproducible installs |
| Typer | CLI commands | Every story ends with a runnable command |
| Pydantic | Typed `config.yaml` | Bad config fails at load time, not mid-run |
| Ollama | Local LLM + embeddings over HTTP | No API keys; OpenAI-compatible |
| pytest | Unit tests | Gives later stories something to fail against |

ADRs this phase: *Local-first with provider ports* · *Python tooling & project layout*

- [x] **P0.S1** git init, `uv init`, src layout, `.gitignore` — *Done when:* `uv run python -c "import rag"` works
- [x] **P0.S2** `config.yaml` + typed loader — *Done when:* invalid config raises a clear error
- [x] **P0.S3** `rag` CLI with an empty `doctor` command — *Done when:* `uv run rag doctor` runs
- [x] **P0.S4** `LLMClient` port + Ollama adapter + `rag llm "…"` — *Done when:* a local answer prints, with latency
- [x] **P0.S5** `Embedder` port + Ollama `bge-m3` adapter + `rag embed "…"` — *Done when:* the vector dimension prints
- [x] **P0.S6** `doctor` checks Ollama, models, disk and config — *Done when:* a missing model shows red with the fix
- [x] **P0.S7** JSONL telemetry logger (stage, ms, tokens) — *Done when:* every LLM and embed call is logged

Tag: `v0-foundations`

---

## Phase 1 — Data Platform Foundation (corpus acquisition)
> **Amended 2026-12-30** (ADR-0005, Proposed). Phase 1 grew from a downloader into a small data platform for files and metadata. Stories from Phase 5 that work on the registry (dbt scaffolding, SCD2, incremental) moved here. See `docs/data-platform-scope.md`, `docs/architecture.md`, `docs/cloud-portability-map.md`.
> **Amended 2026-12-31** (ADR-0003 amendment, Proposed). Raw keys are readable and versioned (`raw/<source>/<document_id>/v<N>.<ext>`), not the sha256. The hash lives in the registry, so the registry moved ahead of the connector: old P1.S6 is now P1.S2b.
> **Amended 2026-12-31** (ADR-0003 amendment, Proposed). Registry schema changes go through Alembic migrations (new story P1.S2c, before S3), because version history is not regenerable once S3 writes it.

**Learning goal:** Ingest from different kinds of source into an immutable, versioned, governed store, using patterns that port to AWS, Azure or GCP.
**Deliverable:** `rag corpus fetch` + `rag corpus verify` + `rag corpus stats` + `dbt build` over the registry

| Tool | Capability used | Why |
|---|---|---|
| httpx | Downloads with retries, conditional GET | Real sources are flaky; hand-rolled first so the problems are felt |
| hashlib | sha256 content addressing | Detects changes and tampering; enables incremental work later |
| DuckDB | Registry store and local warehouse | SQL and Parquet with no server |
| dbt-core + dbt-duckdb | Seeds, staging, tests, SCD2 snapshots, incremental, docs | Portable SQL contract and lineage |
| pypdfium2 | Page count, text-vs-scanned detection | Permissive licence; know your data before you parse it |
| dlt (spike) | Extract/load with state and schema evolution | Compare against the hand-rolled fetch |
| Dagster (optional, time-boxed) | Asset-graph orchestration | Compare against the plain CLI flow |

ADRs this phase: *Corpus scope and storage model* (0003) · *Ingestion ports and PDF library* (0004) · *Phase 1/4/5 redistribution* (0005)

Sources for this phase: a **manual drop folder** (RBI / CERT-In PDFs downloaded in a browser) and the **EDGAR API**. No emulated enterprise sources.

**1A — Scope and contracts**
- [x] **P1.S1** Choose ~25 RBI and CERT-In docs, including superseded pairs; hand-verify URLs and site terms; write `corpus/manifest.csv` with source, document_id, version, effective_date, relation (supersedes / amends / withdrawn), status, provenance and terms note (you — domain judgement) — *Done when:* 25 rows exist and every row's file is in `data/landing/`
- [x] **P1.S1b** Manifest contract: `ManifestRow` Pydantic model, loader, `rag corpus manifest check` — *Done when:* an unknown status, a duplicate `document_id` or a `relates_to` pointing nowhere fails with the row and field named

**1B — Landing and raw**
- [x] **P1.S2** `ObjectStore` port + local filesystem adapter (keys, not paths); contract tests, including an S3-style backend via moto — *Done when:* the same tests pass against both
- [x] **P1.S2b** DuckDB registry as a concrete `core/corpus/` module at `data/registry.duckdb` (git-ignored), pulled forward from S6: documents, versions (`document_id`, `version_no`, `sha256`, size, object key, fetched_at), fetch events; manifest loaded as intent; `latest_version(document_id)` lookup — *Done when:* a version row can be written and read back, and the manifest's 25 rows load as documents
- [ ] **P1.S2c** Alembic migrations for the registry schema: revision `0001` is the S2b schema, upgrade on open, S2b files adopted by stamping, backup before migrating a populated file, newer schema refused — *Done when:* a test revision applies to a populated file without losing rows and leaves a backup, and an S2b-built file opens unchanged
- [ ] **P1.S3** `SourceConnector` port + drop-folder connector + ingest step (first task: `put_if_absent` on `ObjectStore`, both backends): hash each file, compare with the registry's latest version, store only changed bytes under a readable versioned key — *Done when:* a second run stores nothing new and writes no new version; a file edited in place becomes `v2` and `v1` is still readable
- [ ] **P1.S4** `PdfParser` port + pypdfium2 adapter (pulled forward from S13); ingest gates (`%PDF` sniffing, opens, has pages) and quarantine with reason codes — *Done when:* an HTML file renamed `.pdf` and a truncated PDF both land in quarantine
- [ ] **P1.S5** EDGAR connector (declared User-Agent, rate limit, conditional GET) — *Done when:* a filing is fetched idempotently through the same port

**1C — Registry and integrity**
- ~~**P1.S6** DuckDB registry: documents, versions, fetch events; manifest loaded as intent~~ — *moved P1.S2b*
- [ ] **P1.S7** Lockfile + `corpus verify`: re-hash every stored object against the registry, and report registry rows with no object and objects with no registry row — *Done when:* an edited file is flagged

**1D — dbt on the registry** *(moved from Phase 5)*
- [ ] **P1.S8** `dbt init`; manifest as a seed; registry as a source; `stg_documents`
- [ ] **P1.S9** Registry tests: valid status, hash length, supersedes target exists — *Done when:* you have seen a build fail on bad data
- [ ] **P1.S10** SCD2 snapshot drives `status=active`
- [ ] **P1.S11** Incremental model: only new or changed versions are processed
- [ ] **P1.S12** `dbt docs`: lineage from manifest to registry to profile

**1E — Profile and gates**
- [ ] **P1.S13** `corpus stats` on the S4 `PdfParser` adapter: pages and scanned pages per doc — *Done when:* a profile table prints (tables per doc moved to Phase 4)

**1F — Orchestration and tool comparison**
- [ ] **P1.S14** One CLI command runs fetch → verify → profile → `dbt build`
- [ ] **P1.S15** dlt spike redoing P1.S5; write what it gave and what it cost
- [ ] **P1.S16** (optional) Dagster asset graph over the same steps; the CLI path must still work alone
- [ ] **P1.S17** (optional) `FsspecStore` and `OpenDalStore` adapters behind the `ObjectStore` contract; run the shared suite against both on the moto server; write what each gave and cost

Tag: `v1-corpus`

---

## Phase 2 — Naive RAG Baseline (`v1_naive`)
**Learning goal:** Build the simplest RAG that works, and watch exactly how it fails.
**Deliverable:** `rag ask "…"` end to end

| Tool | Capability used | Why |
|---|---|---|
| pypdfium2 | Plain text extraction | The deliberately naive parser |
| Qdrant (local mode) | Vector store without Docker | Same API as the server and cloud versions; saves disk |
| Ollama | Generation | — |

ADRs this phase: *Vector store choice* · *Deliberately naive baseline*

- [ ] **P2.S1** Extract text into `pages.jsonl`
- [ ] **P2.S2** Fixed 1000-char splitter into `chunks.jsonl`; `rag inspect chunk <id>` — *Done when:* you can see header pollution and split tables
- [ ] **P2.S3** `VectorStore` port + Qdrant adapter; `rag index`
- [ ] **P2.S4** `rag search "…"` shows top-k with scores and source
- [ ] **P2.S5** Naive prompt; `rag ask`
- [ ] **P2.S6** Failure diary: 10 real questions, failures recorded in `docs/failures.md` (you)

Tag: `v2-naive`

---

## Phase 3 — Evaluation Harness
**Learning goal:** You can't improve what you can't measure. Every change gets a number.
**Deliverable:** `rag eval retrieval --run <name>` + `rag compare a b`

| Tool | Capability used | Why |
|---|---|---|
| Hand-written metrics | Recall@k, MRR, NDCG | Writing them is how you learn them |
| pytest | Metric unit tests | Metrics with bugs give confident lies |

ADRs this phase: *Golden set design & categories* · *Retrieval metric choice*

- [ ] **P3.S1** Golden set schema + first 10 questions (you write them: question, category, relevant doc_id+page)
- [ ] **P3.S2** Recall@k (you implement) + test
- [ ] **P3.S3** MRR + NDCG@k + tests
- [ ] **P3.S4** Eval runner with breakdown by category
- [ ] **P3.S5** Run registry: config snapshot + git sha + metrics → `results/runs.jsonl`
- [ ] **P3.S6** `rag compare` diff table with ▲/▼ per category
- [ ] **P3.S7** Grow the golden set to 30 (exact, conceptual, superseded-trap, multi-hop, unanswerable)
- [ ] **P3.S8** Freeze the baseline run `naive`

Tag: `v3-eval` · **Exit gate:** baseline Recall@10 and MRR per category recorded

---

## Phase 4 — Data Engineering I: Layout-Aware Parsing (Bronze)
> **Amended 2026-12-30** (ADR-0005, Proposed). Narrowed to parsing only. The skip-unchanged logic is now a registry query, and the medallion ADR is largely settled by Phase 1.

**Learning goal:** Structure is information. Tables and headings must survive parsing.
**Deliverable:** `data/bronze/elements.parquet` + a side-by-side parse viewer

| Tool | Capability used | Why |
|---|---|---|
| Docling | Layout analysis, tables → Markdown, element types | Keeps reading order and tables |
| Parquet (pyarrow) | Columnar bronze layer | The input dbt and Spark read |

ADRs this phase: *Parser choice (Docling vs pypdfium2)* · *Medallion layers on Parquet* (short confirmation of Phase 1 decisions)

- [ ] **P4.S1** Parse one doc with Docling; compare with pypdfium2 output side by side
- [ ] **P4.S2** Bronze schema: version_id, page, order, element_type, text, table_md, parser, config_hash
- [ ] **P4.S3** Batch parse driven by the registry — *Done when:* a rerun skips versions that already have a bronze artifact
- [ ] **P4.S4** Reindex from bronze, no cleaning yet → `rag compare naive bronze` (watch table questions)
- [ ] **P4.S5** Extend the `PdfParser` port with Docling; benchmark parsers on the real PDFs
- [ ] **P4.S6** OCR route for pages flagged scanned in Phase 1; check Hindi / bilingual extraction on RBI samples
- [ ] **P4.S7** Tables per doc: Docling's count versus any cheap heuristic (moved from Phase 1)

Tag: `v4-bronze`

---

## Phase 5 — Data Engineering II: dbt Silver & Gold
> **Amended 2026-12-30** (ADR-0005, Proposed). Narrowed to text cleansing. Stories marked *moved* now live in Phase 1; the dbt project, registry models and SCD2 snapshot already exist when this phase starts.

**Learning goal:** Data quality is a contract that is enforced *before* indexing.
**Deliverable:** `dbt build` produces tested gold chunks-ready data; the lineage graph traces any chunk back to its PDF page

| Tool | Capability used | Why |
|---|---|---|
| dbt-core + dbt-duckdb | Models, `ref()`, tests, snapshots, incremental, docs | SQL transforms with lineage and contracts |
| DuckDB | Local analytical engine reading Parquet | Warehouse power, zero infra |

ADRs this phase: *dbt + DuckDB for transforms* · *Data contracts for RAG* · *Document versioning via SCD2 snapshots*

- [ ] **P5.S1** Add bronze as a dbt source and run the first element model (`dbt init` and the manifest seed moved to P1.S8)
- [ ] **P5.S2** `stg_elements` staging model (typing, renaming)
- [ ] **P5.S3** Silver: header/footer detection with window functions (you write the rule)
- [ ] **P5.S4** Silver: normalization macros (hyphenation, ligatures, whitespace)
- [ ] **P5.S5** Text tests: not_null, accepted_values, custom token-length test (registry tests moved to P1.S9) — *Done when:* a build fails on bad text
- [ ] **P5.S6** Gold: section path from the heading hierarchy
- [ ] **P5.S7** Gold: join `dim_document` from the Phase 1 registry (status, role, effective_date)
- ~~**P5.S8** SCD2 snapshot drives `status=active`~~ — *moved to P1.S10*
- [ ] **P5.S9** Apply the Phase 1 incremental pattern to elements: only changed versions are reprocessed
- [ ] **P5.S10** `dbt docs`: trace one bad chunk back to its page, through the registry (extends P1.S12)
- [ ] **P5.S11** Reindex from gold → `rag compare bronze gold`

Tag: `v5-dbt`

---

## Phase 6 — Chunking & Embeddings
**Learning goal:** How you cut the text decides what can be found.
**Deliverable:** `rag chunk --strategy {fixed,token,structure}` + a comparison of embedding models

| Tool | Capability used | Why |
|---|---|---|
| Tokenizer (model's own) | Token-accurate sizes | Characters ≠ tokens |
| Ollama embeddings | bge-m3, nomic-embed-text | Compare two models through the same port |

ADRs this phase: *Chunking strategy* · *Embedding model*

- [ ] **P6.S1** Token-based splitter replaces the char splitter
- [ ] **P6.S2** Chunk size sweep 256 / 512 / 1024 → 3 runs compared
- [ ] **P6.S3** Structure-aware chunker (section boundaries, tables never split)
- [ ] **P6.S4** Contextual chunk headers (doc title + section prepended before embedding)
- [ ] **P6.S5** Embedding model comparison
- [ ] **P6.S6** Parent-child chunk generation (child ~300, parent ~1500 tokens, `parent_id`)

Tag: `v6-chunking`

---

## Phase 7 — Hybrid Retrieval & Filtering
**Learning goal:** Semantic search and keyword search fail differently, so fuse them. Filter before you score.
**Deliverable:** `rag search --mode {dense,bm25,hybrid}`

| Tool | Capability used | Why |
|---|---|---|
| SQLite FTS5 | `bm25()` ranking | Exact clause IDs, acronyms, no extra service |
| Qdrant payload index + filter | Pre-retrieval filtering | Superseded and restricted docs never get scored |

ADRs this phase: *Hybrid search with RRF* · *Pre-filter vs post-filter*

- [ ] **P7.S1** FTS5 index + `--mode bm25`
- [ ] **P7.S2** Eval bm25-only: where it wins and where it loses, by category
- [ ] **P7.S3** Reciprocal Rank Fusion (you implement)
- [ ] **P7.S4** `status=active` pre-filter → superseded traps
- [ ] **P7.S5** Experiment: pre-filter vs post-filter (recall loss with post-filtering)

Tag: `v7-hybrid`

---

## Phase 8 — Reranking & Context Assembly
**Learning goal:** Recall finds the candidates; precision picks the evidence.
**Deliverable:** `rag search --rerank` with latency shown

| Tool | Capability used | Why |
|---|---|---|
| sentence-transformers CrossEncoder | bge-reranker-v2-m3 / MiniLM | Joint query–doc scoring |

ADRs this phase: *Reranker model & candidate pool size*

- [ ] **P8.S1** `Reranker` port + adapter
- [ ] **P8.S2** Top-30 → top-5; measure quality vs latency
- [ ] **P8.S3** Parent expansion after reranking
- [ ] **P8.S4** Context budget & ordering experiment (lost-in-the-middle)

Tag: `v8-rerank`

---

## Phase 9 — Query Transformation
**Learning goal:** Sometimes the fix is in the question, not the search.
**Deliverable:** `rag search --transform {none,rewrite,hyde,multi,auto}`

| Tool | Capability used | Why |
|---|---|---|
| Ollama (small model) | Rewrites, hypothetical answers, sub-questions | Cheap LLM calls before retrieval |

ADRs this phase: *Conditional query transforms*

- [ ] **P9.S1** Query rewrite
- [ ] **P9.S2** HyDE behind a flag → ablation by category (watch exact-ID queries get worse)
- [ ] **P9.S3** Multi-query + RRF (RAG-Fusion)
- [ ] **P9.S4** Router: exact IDs skip transforms (you write the rules)
- [ ] **P9.S5** Ingest 3 SEC 10-Ks through the same pipeline (proves the pipeline is reusable)
- [ ] **P9.S6** Decomposition for multi-hop questions (comparisons across companies)

Tag: `v9-transforms`

---

## Phase 10 — Grounded Generation & Answer Evaluation
**Learning goal:** An answer is only as good as its proof, and a judge is only as good as its calibration.
**Deliverable:** cited answers + `rag eval answers` (DeepEval)

| Tool | Capability used | Why |
|---|---|---|
| DeepEval | Faithfulness, answer relevancy, contextual precision/recall; pytest integration | Ready-made judge metrics + CI |
| RAGAS | Same metrics, different implementation | Cross-check the judges |
| Claude (optional judge) | Strong external judge | Avoid a model grading itself |

ADRs this phase: *Citation format* · *Eval framework & judge model*

- [ ] **P10.S1** Grounded prompt with required `[doc_id | p.X | §Y]` citations
- [ ] **P10.S2** Citation parser + validator (does the cited chunk exist and was it retrieved?)
- [ ] **P10.S3** Abstention: "Not found in active documents"
- [ ] **P10.S4** DeepEval setup with a local judge
- [ ] **P10.S5** Judge calibration: hand-label 20 answers, measure agreement
- [ ] **P10.S6** RAGAS cross-check
- [ ] **P10.S7** pytest regression gate on answer metrics

Tag: `v10-grounded`

---

## Phase 11 — Corrective & Agentic Control Flow
**Learning goal:** Let the system notice when retrieval failed, and keep its loops bounded.
**Deliverable:** `rag ask --graph crag`

| Tool | Capability used | Why |
|---|---|---|
| Plain Python | State machine | Learn the concept without a framework |
| LangGraph | StateGraph, conditional edges, checkpointing, tool calling | See what the framework adds |

ADRs this phase: *Plain Python vs LangGraph for orchestration*

- [ ] **P11.S1** Evidence grader (relevant / ambiguous / irrelevant)
- [ ] **P11.S2** CRAG as a plain Python state machine, `max_retries=1`
- [ ] **P11.S3** Eval: abstention accuracy, latency and cost of the retry
- [ ] **P11.S4** Port to LangGraph; compare the code and capabilities
- [ ] **P11.S5** Agentic RAG: search as a tool the LLM calls

Tag: `v11-crag`

---

## Phase 12 — Security
**Learning goal:** Fail closed. Treat retrieved text as untrusted data.
**Deliverable:** a security test suite that must stay green

| Tool | Capability used | Why |
|---|---|---|
| Qdrant filters + FTS5 WHERE | Role-based access control before retrieval | Never retrieve what the user can't see |
| Regex + small classifier | Input guard, PII redaction | Cheap, deterministic first line |

ADRs this phase: *Access-control model* · *Prompt-injection defence*

- [ ] **P12.S1** User roles + ACL filter on both indexes
- [ ] **P12.S2** Leakage test suite — *Done when:* 0 leaks across all roles
- [ ] **P12.S3** Plant an injection PDF through the real pipeline; attack the system
- [ ] **P12.S4** Defences: delimiters / spotlighting, instruction hierarchy, output check
- [ ] **P12.S5** Input guard + PII redaction in logs

Tag: `v12-secure`

---

## Phase 13 — Production Readiness
**Learning goal:** Fast, observable and safe to change.
**Deliverable:** `make eval` regression gate + final report `v2-naive` vs `v13`

| Tool | Capability used | Why |
|---|---|---|
| Arize Phoenix | Local tracing UI | See one bad answer's full path |
| SQLite | Exact + semantic cache | No extra service |
| Ollama quantization tags | Q4_K_M vs Q5_K_M | Quality vs speed on your hardware |

ADRs this phase: *Caching strategy* · *Observability*

- [ ] **P13.S1** Per-stage latency, p50/p95
- [ ] **P13.S2** Tracing with Phoenix
- [ ] **P13.S3** Exact query cache
- [ ] **P13.S4** Semantic cache + false-hit experiment
- [ ] **P13.S5** Document update scenario: supersede + amendment, end to end
- [ ] **P13.S6** Quantization comparison
- [ ] **P13.S7** One-command regression gate + final benchmark report

Tag: `v13-production`

---

## Phase 14 — Scale with Spark (optional)
**Learning goal:** Know when one machine stops being enough.
**Deliverable:** Spark pipeline over a bulk EDGAR corpus + a Spark vs DuckDB benchmark

| Tool | Capability used | Why |
|---|---|---|
| PySpark (local[*]) | DataFrames, `mapInPandas`, pandas UDFs, Spark UI | Parallel parsing and embedding |
| Spark ML MinHashLSH | Near-duplicate detection | Boilerplate dedup at scale |

ADRs this phase: *When to choose Spark vs dbt/DuckDB*

- [ ] **P14.S1** PySpark basics: lazy evaluation, DataFrames, Spark UI
- [ ] **P14.S2** Port the silver cleaning to Spark; compare with the dbt SQL
- [ ] **P14.S3** MinHashLSH near-dup detection → retrieval effect
- [ ] **P14.S4** Bulk EDGAR corpus: parallel parse + benchmark
- [ ] **P14.S5** Batch embeddings with pandas UDFs

Tag: `v14-spark`

---

## Phase 15 — Cloud Portability
**Learning goal:** Same pipeline, different platform. The ports pay off.
**Deliverable:** `config.yaml` provider switch + a local vs cloud eval comparison

| Tool | Capability used | Why |
|---|---|---|
| Bedrock / Azure AI Foundry / Vertex AI | Hosted LLM + embeddings | Enterprise targets |

ADRs this phase: *Cloud target & mapping to managed RAG services*

- [ ] **P15.S1** Cloud `LLMClient` adapter
- [ ] **P15.S2** Cloud `Embedder` adapter (reindex required: learn why)
- [ ] **P15.S3** Same golden set, local vs cloud comparison
- [ ] **P15.S4** Map our pipeline to Bedrock KB / Azure AI Search / Vertex AI Search

Tag: `v15-portable`

---

## Electives
- GraphRAG experiment (see why the blueprint says to skip it)
- Rebuild the pipeline in LlamaIndex in ~50 lines and see what it chose for you
- Long-context vs RAG comparison
