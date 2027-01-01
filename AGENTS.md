# Agent Context

> Source-of-truth context for any AI agent contributing to this repository.  
> If you edit code, read this first. If instructions conflict, this file wins unless the conflict is explicitly resolved in an ADR.

## Project Identity

- **Name**: `rag` (package name)
- **Purpose**: A learning build for a **local-first enterprise RAG pipeline** that answers regulatory and compliance questions over RBI / CERT-In circulars and SEC 10-K filings.
- **Philosophy**: Understand every layer before abstracting it. Local by default, cloud-portable by design.
- **Target hardware**: Apple Silicon (M2 Pro, 16 GB RAM). Local inference via Ollama.

## Must-Read Documents

Read these before proposing changes:

1. `README.md` — one-liner project description and quick-start.
2. `PLAN.md` — full learning roadmap, phase goals, story cards, and deliverables.
3. `docs/adr/` — architecture decision records (start with the ADRs for the current phase).
4. `docs/ai-tooling-landscape.md` — why we picked or are considering each tool.

## Tech Stack

| Layer | Choice | Constraint |
|-------|--------|------------|
| Language | Python 3.12+ | Locked in `pyproject.toml` and `.python-version` |
| Packaging | `uv` + `uv_build` | Use `uv sync`, `uv run`, `uv add` |
| Layout | `src/rag/` | Never import from the repo root; always from `src/rag/` |
| CLI | Typer | Every story ends with a runnable command |
| Config | Pydantic Settings | Bad config fails at load time |
| LLM | Ollama (local) | Provider port: `LLMClient` |
| Embeddings | Ollama (`bge-m3`) | Provider port: `Embedder` |
| Vector store | Qdrant | Provider port: `VectorStore` |
| Reranker | TBD / optional | Provider port: `Reranker` |
| Tests | pytest | Unit tests for every non-trivial module |
| Evals | DeepEval + RAGAS | Phase 1 onward |
| Telemetry | JSONL | Per-call stage, latency, tokens in `results/calls.jsonl`; eval run records in `results/runs.jsonl` |

## Architecture

### Provider ports (adapter pattern)

All model-facing capabilities are hidden behind provider ports so we can swap local and cloud implementations without touching business logic.

```
┌─────────────────────────────────────────────────────────────┐
│                         Application                         │
│  ┌─────────┐  ┌─────────┐  ┌──────────┐  ┌─────────────┐  │
│  │ ingest  │  │  query  │  │  doctor  │  │   compare   │  │
│  └────┬────┘  └────┬────┘  └────┬─────┘  └──────┬──────┘  │
└───────┼────────────┼────────────┼───────────────┼──────────┘
        │            │            │               │
        ▼            ▼            ▼               ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐  ┌──────────────┐
  │LLMClient │ │ Embedder │ │VectorStore│  │  Reranker    │
  │  port    │ │   port   │ │   port    │  │   port       │
  └────┬─────┘ └────┬─────┘ └────┬──────┘  └──────┬───────┘
       │            │            │                │
       ▼            ▼            ▼                ▼
   ┌────────┐  ┌────────┐  ┌──────────┐    ┌──────────┐
   │ Ollama │  │ Ollama │  │  Qdrant  │    │  Flash/  │
   │adapter │  │adapter │  │  local   │    │  local   │
   └────────┘  └────────┘  └──────────┘    └──────────┘
```

Ingestion ports (ADR-0004, Proposed) follow the same rules: `SourceConnector` (drop folder), `ObjectStore` (local filesystem, S3-style) and `PdfParser` (pypdfium2).

Rules for ports:
- Each port is a Python abstract base class or protocol in `src/rag/ports/`.
- Implementations live in `src/rag/adapters/<provider>/`.
- Adapters MUST NOT leak provider-specific types into the application layer.
- Configuration selects the provider; the rest of the code stays provider-agnostic.

### Module layout

```
src/rag/
├── __init__.py
├── cli/              # Typer commands
├── config/           # Pydantic settings and loaders
├── ports/            # Abstract interfaces
├── adapters/         # Concrete provider implementations
├── core/             # Business logic (ingest, retrieve, generate)
├── eval/             # Evaluation harness and metrics
├── telemetry/        # JSONL logging
└── utils/            # Shared helpers
```

## Workflow

### How changes are made

1. **Proposal first**. Every change starts as an OpenSpec change: proposal → design → specs → tasks → implement → archive.
2. **No direct commits from agents unless explicitly asked**. The repository is in review-before-commit mode.
3. **One small change → one commit**. Commit convention: `feat(P0.S1): description`.
4. **ADR for significant decisions**. If a change involves a non-obvious tool or design choice, write or update a `docs/adr/` record.
5. **Tests before archive**. Every module that can be unit-tested SHOULD have tests before its change is archived.

### Phase discipline

- Phases are sequential learning goals.
- Each phase ends with a demoable deliverable, eval comparison, phase report, and git tag (`vN-<name>`).
- Do not skip ahead to Phase N+1 tools just because they are trendy.

## Coding Conventions

### Python

- Type hints everywhere except the most trivial one-liners.
- `from __future__ import annotations` in new modules.
- Prefer `pathlib.Path` over `os.path`.
- Prefer dataclasses or Pydantic models over raw dicts.
- Handle errors explicitly; no bare `except:`.
- Use `logging` via a structured formatter; do not print directly in library code.

### Naming

- Modules and packages: `snake_case`.
- Classes: `PascalCase`.
- Functions and variables: `snake_case`.
- Constants: `SCREAMING_SNAKE_CASE`.
- Provider port implementations: `{Provider}{Capability}Adapter` (for example, `OllamaLLMClient`).

### Imports

```python
# 1. stdlib
# 2. third-party
# 3. first-party (from rag.xxx import ...)
```

Use `isort` ordering; keep first-party imports absolute from `rag`.

## Testing

- Unit tests live in `tests/` mirroring `src/rag/` structure.
- Use pytest fixtures for shared setup.
- Mock external services (Ollama, Qdrant) in unit tests; integration tests are opt-in and labeled.
- Every bug fix should include a regression test.

## Quality Gates

Before asking a human to review:

- [ ] `uv run ruff check .` passes (when enabled).
- [ ] `uv run pytest` passes.
- [ ] `uv run validate-agent-context` passes.
- [ ] New code has type hints.
- [ ] OpenSpec artifacts are complete and consistent.
- [ ] ADRs are updated if the change affects architecture or tooling.

## Agent Memory

Cross-session project memory lives in `.agents/memory/` (Basic Memory project `enterprise-rag`, MCP server `basic-memory`). Notes are plain markdown and are committed with the repo. The search index is not stored here.

- **Session start**: call `bm_recent` and `bm_search` (project `enterprise-rag`) for the task topic before asking the user to re-explain.
- **Save with `bm_write`** when a decision is made, a bug root cause is found, a trade-off is chosen, or a story finishes. Use `- [decision]`, `- [issue]`, `- [todo]` observations and `[[wiki links]]` to related notes.
- **Where facts belong**: architecture choices go in `docs/adr/`, requirements in `openspec/`, conventions here. Memory holds status, rationale, lessons and open threads.
- **Never save**: secrets or credentials, raw RBI / CERT-In / 10-K text, or anything easily re-derived from the code.
- **Code structure questions** ("what calls X?"): use the graphify graph in `graphify-out/` (`graphify query`, `graphify callers NAME`) before grepping widely. Refresh with `graphify update .`.
- `.remember/` is a Claude Code-only auto-log and is gitignored. Do not rely on it from other tools.

## What Agents Should NOT Do

- Do not add cloud-only dependencies without an ADR.
- Do not hardcode provider-specific behavior outside `adapters/`.
- Do not commit generated files (`__pycache__`, `.venv`, build artifacts).
- Do not skip tests because "it is just a learning project."
- Do not rewrite `PLAN.md` or existing ADRs without explicit approval.

## Communication Style

- Be concise; this is a learning build, not a product demo.
- Explain trade-offs when suggesting alternatives.
- Reference specific files, line numbers, or ADRs when making claims.
- If unsure, ask rather than guess.

---

*For Claude-specific workflow cues, see `CLAUDE.md`.*
