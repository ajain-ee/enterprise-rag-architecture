## 1. Dependencies

- [x] 1.1 Add `httpx` as a runtime dependency with `uv add httpx`

## 2. Port

- [x] 2.1 Create `src/rag/ports/` with `LLMResult` (frozen dataclass), `LLMError`, and the `LLMClient` ABC; export them from `rag.ports`

## 3. Ollama adapter

- [x] 3.1 Create `src/rag/adapters/ollama/` with `OllamaLLMClient(client, base_url, model)` posting to `/api/generate` with `stream: false`
- [x] 3.2 Measure latency with `time.perf_counter` and read token counts from `prompt_eval_count` and `eval_count`
- [x] 3.3 Map connect errors, timeouts, non-2xx statuses (404 hints `ollama pull`) and malformed JSON to `LLMError`
- [x] 3.4 Add `from_settings(AppSettings)` that builds an `httpx.Client` with the configured timeout

## 4. CLI

- [x] 4.1 Create `src/rag/cli/llm.py` with the `llm` command and a `--config` option defaulting to `config.yaml`
- [x] 4.2 Catch `ConfigError` and `LLMError`, print to stderr, exit 1
- [x] 4.3 Register the command in `src/rag/cli/__init__.py`

## 5. Tests

- [x] 5.1 Add adapter tests with `httpx.MockTransport`: success with tokens, success without tokens, connection refused, timeout, 404, 500, malformed body
- [x] 5.2 Add a test that `rag.ports` imports no provider library
- [x] 5.3 Add CLI tests with a fake `LLMClient`: answer and latency printed, `LLMError` and `ConfigError` give exit 1 with no traceback

## 6. Thinking flag

- [x] 6.1 Add `llm.think` (default false) to settings and `config.yaml`, send it from the adapter, and test both values

## 7. Verification

- [x] 7.1 Run `uv run pytest` and confirm all tests pass
- [x] 7.2 With Ollama running and the model pulled, run `uv run rag llm "Say hello"` and confirm an answer and latency print
- [x] 7.3 Stop Ollama, rerun, and confirm a readable error and exit code 1
- [x] 7.4 Run `uv run validate-agent-context` and confirm it passes
