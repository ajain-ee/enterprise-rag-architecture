## Why

Retrieval needs text turned into vectors, and ADR 0001 says every model-facing capability sits behind a port. P0.S5 adds the `Embedder` port, an Ollama `bge-m3` adapter, and `rag embed "…"`, which prints the vector dimension. This proves the embedding path works locally before Phase 2 builds an index on it.

## What Changes

- Add `Embedder` as an abstract port in `src/rag/ports/` with `embed(texts: list[str])`, returning an `EmbeddingResult` (vectors, model, latency, dimension).
- Add `OllamaEmbedder` in `src/rag/adapters/ollama/` that calls Ollama's `/api/embed` using `embedder.model` from config.
- Move the HTTP and error mapping shared with the LLM adapter into one helper in `src/rag/adapters/ollama/`, so both adapters behave the same.
- Add `rag embed "<text>"`, which prints the dimension, latency, and the first few numbers.
- Add `EmbedderError` for provider failures.
- Add unit tests with a mocked HTTP transport.

## Capabilities

### New Capabilities

- `embedder`: The `Embedder` port and its Ollama adapter.

### Modified Capabilities

- `cli`: gains the `embed` command.
- `llm-client`: no requirement changes. Its adapter is refactored onto the shared HTTP helper and its existing tests must still pass.

## Impact

- New files: `src/rag/ports/embedder.py`, `src/rag/adapters/ollama/embedder.py`, `src/rag/adapters/ollama/_http.py`, `src/rag/cli/embed.py`, tests.
- Modified files: `src/rag/ports/__init__.py`, `src/rag/adapters/ollama/__init__.py`, `src/rag/adapters/ollama/llm.py`, `src/rag/cli/__init__.py`.
- No new dependencies and no config changes. `embedder.model` already exists.
- Batching strategy, normalization and telemetry are out of scope.
