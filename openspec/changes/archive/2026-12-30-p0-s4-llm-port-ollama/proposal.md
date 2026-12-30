## Why

The first model-facing capability must sit behind a provider port so local and cloud models can be swapped through config (ADR 0001). P0.S4 adds the `LLMClient` port, an Ollama adapter, and `rag llm "…"`, so we can see a local answer and its latency before building anything on top. P0.S3 supplies the CLI that hosts the command.

## What Changes

- Add `LLMClient` as an abstract port in `src/rag/ports/` with a provider-neutral request and result type (text, model, latency in ms, token counts).
- Add `OllamaLLMClient` in `src/rag/adapters/ollama/` that calls Ollama's `/api/generate` over HTTP, using `base_url`, `timeout_seconds` and `llm.model` from config.
- Add `rag llm "<prompt>"`, which loads config, calls the client, and prints the answer plus latency.
- Add `httpx` as a runtime dependency.
- Map connection, timeout and HTTP failures to a single `LLMError` so the CLI shows a clear message instead of a traceback.
- Add unit tests with a mocked HTTP transport. No test needs a running Ollama.

## Capabilities

### New Capabilities

- `llm-client`: The `LLMClient` port and its Ollama adapter.

### Modified Capabilities

- `cli`: gains the `llm` command (this capability is introduced by change `p0-s3-cli-doctor`, so S3 must be applied first).

## Impact

- New files: `src/rag/ports/`, `src/rag/adapters/ollama/`, `src/rag/cli/llm.py`, tests under `tests/ports`, `tests/adapters/ollama`, `tests/cli`.
- Modified files: `pyproject.toml`, `uv.lock`, `src/rag/cli/__init__.py`.
- `rag llm` needs a default config location. It reads `config.yaml` from the current directory, with a `--config` option to override. `doctor` is unchanged.
- Telemetry logging of these calls is P0.S7, not here.
