# GenAI / RAG Tooling Landscape

> Living research document for the **Enterprise RAG — learning build**.  
> Purpose: map the tools and patterns we might adopt, and anchor our project choices in where the industry is heading.

## Table of Contents

1. [Scaffolding & Project Setup](#1-scaffolding--project-setup)
2. [AI-Assisted SDLC](#2-ai-assisted-sdlc)
3. [Local-First RAG Stack](#3-local-first-rag-stack)
4. [Productivity Patterns](#4-productivity-patterns)
5. [How This Project Aligns](#5-how-this-project-aligns)
6. [Watch List](#6-watch-list)

---

## 1. Scaffolding & Project Setup

### Python packaging

| Tool | Role | Why it matters |
|------|------|----------------|
| **uv** | Environment, dependency, and lockfile management | Fast, PEP-compliant, single-tool replacement for `pip` + `venv` + `pip-tools`. Becoming the default for new Python projects. |
| **uv_build** | PEP 517 build backend | Keeps builds consistent with the `uv` toolchain. |
| **Hatch** / **PDM** / **Poetry** | Alternatives | Mature, but `uv` is winning on speed and simplicity. |

### RAG / agent scaffolding templates

| Tool | Role | Best for |
|------|------|----------|
| **LangChain CLI templates** | Scaffolds chains, retrievers, agents | Teams already committed to LangChain/LangGraph. |
| **LlamaIndex `create-lsi`** | Starter with ingestion + query engine | Document-centric RAG with LlamaIndex abstractions. |
| **Copier / Cookiecutter** | Custom repeatable templates | Teams that want their own conventions baked in. |
| **Dify / Flowise / Langflow** | Visual workflow builders | Rapid prototyping, not production code ownership. |

### Our stance

We started with a **bare `uv` + `src/` layout** instead of a framework template. That is intentional: this is a learning build, and we want to understand each layer before hiding it behind abstraction. Later, if we repeat this stack, we can package it as a Copier template.

---

## 2. AI-Assisted SDLC

The biggest shift in 2024–2025 is not code generation; it is agents running the dev loop.

### Layers of the AI SDLC

```
┌─────────────────────────────────────────────────────────────┐
│                      AI-ASSISTED SDLC                       │
├─────────────────────────────────────────────────────────────┤
│  Planning        │  Spec-driven dev, PRD-as-prompt, OpenSpec │
│  Code generation │  Cursor, Windsurf, Claude Code, Copilot   │
│  Multi-file edit │  Aider, Claude Code, Devin                │
│  Review          │  Copilot code review, PR-Agent, CodeRabbit│
│  Test & eval     │  DeepEval, RAGAS, promptfoo, Braintrust   │
│  Docs & context  │  CLAUDE.md, AGENTS.md, ADRs, OpenSpec     │
└─────────────────────────────────────────────────────────────┘
```

### Key tools and patterns

| Category | Tools / Patterns | Notes |
|----------|------------------|-------|
| **Project context** | `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `.aider.conf.yml` | Standard files that tell agents about stack, conventions, and boundaries before they edit. |
| **Spec-driven development** | OpenSpec, PRD-as-prompt | Proposal → design → specs → tasks → implement → archive. Mirrors TDD but for AI-generated code. |
| **Agent memory** | `mem0`, session memory, `.remember/`-style project logs | Agents need persistence across sessions, otherwise they re-discover context. |
| **Human-in-the-loop** | Review-before-commit, plan approval | Essential for safety; our repo is configured this way. |

### Our stance

We use **OpenSpec** for spec-driven workflow and are adding `CLAUDE.md` + `AGENTS.md` as agent context. That matches the emerging standard for agentic teams.

---

## 3. Local-First RAG Stack

Our project is explicitly local-first: Ollama on an M2 Pro with 16 GB RAM, cloud-portable via provider ports.

### Component map

| Layer | Local options | Cloud-portable alternatives | Our planned choice |
|-------|---------------|----------------------------|--------------------|
| **LLM** | Ollama, llama.cpp, LM Studio, Jan | OpenAI, Anthropic, Azure OpenAI, Bedrock | Ollama + provider port |
| **Embeddings** | Ollama (`bge-m3`, `nomic-embed-text`), sentence-transformers, fastembed | OpenAI, Cohere, Voyage | Ollama `bge-m3` + provider port |
| **Vector DB** | Qdrant (local), Chroma, LanceDB, Weaviate, Milvus Lite, sqlite-vss | Pinecone, Weaviate Cloud, Qdrant Cloud | Qdrant + provider port |
| **Hybrid search** | Qdrant sparse vectors, BM25 (`rank-bm25`), SQLite FTS5 | Pinecone hybrid, Weaviate hybrid | Qdrant dense + BM25 / FTS5 |
| **Rerankers** | FlashRank, sentence-transformers cross-encoders, Jina local | Cohere rerank, Voyage | Optional provider-ported reranker |
| **Document parsing** | Docling, Marker, Unstructured, PyMuPDF, pypdf | Cloud OCR / layout APIs | `pypdfium2` in use since P1.S4 behind `PdfParser` (page count, ingest gates); PyMuPDF dropped (AGPL, ADR-0004); Docling and Marker evaluated in Phase 4 |
| **Orchestration** | LangGraph, LlamaIndex Workflows, Temporal, plain Python | Same, plus cloud workflow services | LangGraph for agentic flows |
| **Evaluation** | RAGAS, DeepEval, ARES, custom LLM-as-judge | Braintrust, LastMile | DeepEval + RAGAS locally |
| **Observability** | LangSmith, Langfuse, OpenTelemetry + Phoenix | Same, plus cloud APM | JSONL telemetry + optional Langfuse |

### Why local-first is back

- **Privacy / compliance**: regulatory documents (RBI, CERT-In, SEC filings) should not leave the machine during development.
- **Cost**: no API meter running during experimentation.
- **Latency debugging**: local inference forces you to think about model size, quantization, and batching early.
- **Portability**: a provider-port architecture makes the same code work locally and in production.

### Watch: Model Context Protocol (MCP)

Anthropic’s **MCP** is a new standard for connecting LLMs to external tools and data sources, analogous to LSP for language servers. It is worth watching because our `LLMClient`, `Embedder`, `VectorStore`, `Reranker` provider ports could eventually be exposed as MCP servers or clients.

---

## 4. Productivity Patterns

### Prompt management

- Prompts should be **versioned files** (YAML/JSON/Markdown), not hardcoded strings.
- Tools: **promptfoo**, LangChain Hub, Weights & Biases Prompts.
- Treat prompt changes like code changes: review, test, measure.

### Configuration as typed data

- Use **Pydantic / Pydantic Settings** for config validation.
- Bad config should fail at load time, not mid-run.
- Environment-specific YAMLs are preferable to scattered environment variables.

### Eval-driven development

- Define evals **before** adding features.
- Golden dataset + metrics: answer relevance, context precision, faithfulness, latency, cost.
- Run evals at every phase tag and compare against the previous tag.

### Telemetry and tracing

- Structured **JSONL** logs for stages, latency, tokens.
- OpenTelemetry tracing for multi-step RAG pipelines.
- Track token/latency/cost even for local models (counts matter even if cost is zero).

### Document-driven codebase

- `README.md`, `PLAN.md`, `docs/adr/`, `docs/phases/`.
- This is not bureaucracy; it is **context for agents** so they do not hallucinate architecture.

---

## 5. How This Project Aligns

| Our choice | Industry trend | Status |
|------------|----------------|--------|
| `uv` + `src/` layout | Modern Python packaging | ✅ Done (P0.S1) |
| OpenSpec spec-driven workflow | AI-native SDLC | ✅ In use |
| `CLAUDE.md` / `AGENTS.md` | Agent context files | 🔄 This change |
| `.remember/` + review-before-commit | Agent memory + human-in-the-loop | ✅ In use |
| Ollama + local models | Local-first GenAI | ✅ Planned |
| Provider ports (`LLMClient`, `Embedder`, etc.) | Adapter / MCP-style portability | ✅ Planned |
| Typed `config.yaml` via Pydantic | Typed configuration | 🔄 P0.S2 |
| JSONL telemetry | Observability best practice | 🔄 P0.S7 |
| DeepEval + RAGAS | Eval-driven RAG | 🔄 Phase 1 |
| Docling / Marker | Modern document parsing | 🔄 Phase 1 |

---

## 6. Watch List

Tools and standards to re-evaluate each quarter:

1. **MCP (Model Context Protocol)** — could replace or augment our provider ports.
2. **Claude Code / Aider / Codex** — as multi-file agent editors mature, decide which one becomes the primary agent.
3. **Docling vs. Marker** — benchmark on real RBI / CERT-In PDFs before committing.
4. **LangGraph releases** — agent orchestration patterns are stabilizing quickly.
5. **uv build backend evolution** — `uv_build` is young; watch for recommended migration path.

---

*Last updated: 2026-12-30. Update this doc when a new tool is adopted or a watch-list item is promoted to a project decision.*
