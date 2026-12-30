## 1. Port

- [x] 1.1 Create `src/rag/ports/embedder.py` with `EmbeddingResult` (with `dimension`), `EmbedderError`, and the `Embedder` ABC; export from `rag.ports`

## 2. Shared HTTP helper

- [x] 2.1 Create `src/rag/adapters/ollama/_http.py` with `post_json` that times the call and maps errors to a given error class
- [x] 2.2 Refactor `OllamaLLMClient` onto the helper without changing behavior

## 3. Ollama embedder

- [x] 3.1 Create `src/rag/adapters/ollama/embedder.py` with `OllamaEmbedder` posting to `/api/embed`
- [x] 3.2 Validate non-empty input, vector count, and equal vector lengths
- [x] 3.3 Add `from_settings` and export from `rag.adapters.ollama`

## 4. CLI

- [x] 4.1 Create `src/rag/cli/embed.py` printing dimension, model, latency, and first five numbers, with `--config`
- [x] 4.2 Catch `ConfigError` and `EmbedderError`, print to stderr, exit 1
- [x] 4.3 Register the command in `src/rag/cli/__init__.py`

## 5. Tests

- [x] 5.1 Adapter tests with `httpx.MockTransport`: success, batch, empty input, connection refused, timeout, 404, count mismatch, length mismatch, malformed body
- [x] 5.2 CLI tests with a fake `Embedder`: output, error exit codes, custom config path
- [x] 5.3 Confirm existing LLM adapter tests still pass unchanged

## 6. Verification

- [x] 6.1 Run `uv run pytest` and confirm all tests pass
- [x] 6.2 Run `uv run rag embed "hello"` against local Ollama and confirm dimension 1024 prints
- [x] 6.3 Run with a wrong port in a temp config and confirm a readable error and exit code 1
- [x] 6.4 Run `uv run validate-agent-context` and confirm it passes
