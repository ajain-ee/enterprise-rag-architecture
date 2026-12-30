## Context

S4 established the port/adapter pattern and the Ollama HTTP error handling. `bge-m3` is already pulled locally. Phase 2 will embed many chunks and create a Qdrant collection, which needs the vector dimension.

## Goals / Non-Goals

**Goals:**
- A port Phase 2 indexing can use for batches without a later change.
- `rag embed "…"` prints the dimension from a real local call.
- The dimension is derived from what the model returns, so switching embedding models (P6.S5) needs no code or config change.

**Non-Goals:**
- Batch size limits, retries, or concurrency (Phase 2).
- Vector normalization.
- Telemetry (P0.S7) and the doctor model check (P0.S6).
- Sparse or multi-vector output from `bge-m3`.

## Decisions

- **`embed(texts: list[str]) -> EmbeddingResult`.** `EmbeddingResult` is a frozen dataclass with `vectors: list[list[float]]`, `model`, `latency_ms`, and `prompt_tokens: int | None`. Ollama's `/api/embed` accepts a list, so the CLI passes a one-item list. Alternative: a single-text method. Rejected because Phase 2 would force a port change.
- **`dimension` is a property of `EmbeddingResult`, computed as `len(vectors[0])`.** It is learned from the response, never configured. Alternative: a `dimension` value in `config.yaml`. Rejected because it can silently disagree with the model.
- **Empty input raises `EmbedderError`.** An empty list is a caller bug, and failing early gives a clearer message than a provider error. The adapter also raises if the provider returns a different number of vectors than texts, or vectors of differing lengths.
- **Shared `post_json` helper** in `adapters/ollama/_http.py`. It performs the POST, measures latency, and converts connection errors, timeouts, 404 (with `ollama pull` hint), other non-2xx statuses, and non-JSON bodies into the caller's error class. `OllamaLLMClient` is refactored to use it. Alternative: copy the code. Rejected to avoid two adapters drifting apart.
- **Separate `EmbedderError`** rather than reusing `LLMError`, so callers catch the failure of the capability they used.
- **CLI output:** dimension, model, latency, and the first 5 numbers. Errors go to stderr with exit code 1, like `rag llm`. The default config is `config.yaml` with `--config` to override.

## Risks / Trade-offs

- **[Risk]** Refactoring the LLM adapter could change S4 behavior. **Mitigation:** its existing tests must pass unchanged.
- **[Trade-off]** Deriving the dimension from a response means an empty-vector provider bug surfaces as an error at embed time. Acceptable.

## Open Questions

- None.
