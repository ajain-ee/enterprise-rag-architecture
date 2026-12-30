# Claude Project Context

> Optimized context for Claude Code and Claude-in-IDE when working on the `rag` learning build.  
> Read this file, then read `AGENTS.md` for the broader source of truth. If they conflict, prefer `AGENTS.md` unless this file explicitly overrides for Claude-specific workflow reasons.

## One-Sentence Purpose

Build a **local-first enterprise RAG pipeline** that answers regulatory/compliance questions over RBI / CERT-In circulars and SEC 10-K filings, with every model-facing service behind a swappable provider port.

## Quick Orientation

| Document | Why read it |
|----------|-------------|
| `README.md` | One-liner project description and quick-start |
| `AGENTS.md` | Project identity, stack, architecture, conventions, quality gates |
| `PLAN.md` | Full roadmap: phases, stories, deliverables, tags |
| `docs/adr/` | Architecture decisions (read the ones for the current phase first) |
| `docs/ai-tooling-landscape.md` | Why each tool was chosen and what to watch |

## Tech Stack for Claude

- **Python 3.12+**, managed with `uv`.
- **Package layout**: `src/rag/`. Import as `from rag.xxx import ...`.
- **CLI**: Typer. Every story should end with a runnable `uv run rag <command>`.
- **Config**: Pydantic Settings; invalid config must fail at load time.
- **Models**: Ollama locally (`qwen3.5:4b` for LLM, `bge-m3` for embeddings).
- **Vector DB**: Qdrant local.
- **Tests**: pytest.
- **Spec workflow**: OpenSpec (`openspec/changes/`, `openspec/specs/`).
- **Validation**: `uv run validate-agent-context`.

## Architecture You Must Preserve

### Provider ports

All external/model capabilities are behind abstract ports:

```
Application  ──▶  LLMClient port  ──▶  OllamaLLMClient
              ──▶  Embedder port   ──▶  OllamaEmbedder
              ──▶  VectorStore port ──▶  QdrantVectorStore
              ──▶  Reranker port    ──▶  (optional)
```

- Ports go in `src/rag/ports/`.
- Implementations go in `src/rag/adapters/<provider>/`.
- Never let provider types leak into `src/rag/core/` or CLI commands.

### Directory conventions

```
src/rag/
├── cli/        # Typer commands
├── config/     # Pydantic settings
├── ports/      # Abstract interfaces
├── adapters/   # Provider implementations
├── core/       # Business logic
├── eval/       # Evaluation harness
├── telemetry/  # JSONL logging
└── utils/      # Shared helpers

tests/          # Mirror src/rag/ structure
docs/adr/       # Architecture decision records
openspec/       # Spec-driven change workflow
```

## Claude Workflow Rules

1. **Start with OpenSpec**. Before writing application code, ensure there is an active OpenSpec change with complete proposal, design, specs, and tasks. If one does not exist, offer to create it.
2. **Read context first**. Before editing, read `AGENTS.md`, the active OpenSpec change artifacts, and any relevant ADRs.
3. **One change → one commit**. Do not batch unrelated work. Commit message format: `feat(P0.S1): description`.
4. **Do not commit without approval**. The repo is in review-before-commit mode. Stage changes and summarize for human review; do not run `git commit` unless explicitly asked.
5. **Add tests**. Every non-trivial module should have pytest coverage. Mock Ollama/Qdrant in unit tests.
6. **Update ADRs for architectural choices**. If a change picks a new tool or pattern, write/update `docs/adr/`.
7. **Run quality gates before handing off**:
   - `uv run pytest`
   - `uv run validate-agent-context`
   - Type-check manually if types changed
8. **Explain trade-offs**. When suggesting alternatives, reference `docs/ai-tooling-landscape.md` or industry practice.

## Code Style for Claude

- Type hints everywhere.
- `from __future__ import annotations` in new modules.
- Use `pathlib.Path`, not `os.path`.
- Prefer Pydantic models or dataclasses over dicts.
- No bare `except:`.
- Use structured logging; no direct `print` in library code.
- Import order: stdlib → third-party → `from rag.xxx import ...`.

## What to Avoid

- Adding cloud-only APIs without an ADR.
- Hardcoding provider logic outside `adapters/`.
- Skipping tests or validation because the project is "just for learning."
- Rewriting `PLAN.md`, existing ADRs, or archived OpenSpec artifacts without explicit permission.
- Using placeholders like `TODO`, `FIXME`, or `<name>` in committed docs.

## When to Pause and Ask

- The change affects multiple provider ports.
- A proposed dependency is not in `docs/ai-tooling-landscape.md`.
- The implementation reveals that the spec or design was wrong.
- You are unsure whether something is a breaking change.

## Claude-Specific Commands

Run these when relevant:

```bash
# Sync environment
uv sync

# Run the package import smoke test
uv run python -c "import rag"

# Validate agent context files
uv run validate-agent-context

# Run tests
uv run pytest

# Check OpenSpec status for the active change
openspec status --change <change-name> --json
```

---

*For cross-agent rules and deeper project background, see `AGENTS.md`.*
