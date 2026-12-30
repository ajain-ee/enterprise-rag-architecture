## Context

ADR 0001 requires ports in `src/rag/ports/` and implementations in `src/rag/adapters/<provider>/`, with no provider types leaking into the application layer. `load_config` and the `llm`/`ollama` settings already exist (P0.S2). The CLI skeleton arrives in P0.S3. The target machine is an M2 Pro with 16 GB, so the first call may be slow while the model loads.

## Goals / Non-Goals

**Goals:**
- A port that later code (generation in P2, query rewrite in P9) can depend on without knowing about Ollama.
- `rag llm "…"` prints an answer and its latency from a local model.
- Failures (Ollama down, model not pulled, timeout) produce one readable error.

**Non-Goals:**
- Streaming output, chat history, system prompts, or sampling parameters beyond the model name.
- Checking that the model is pulled ahead of time (P0.S6 `doctor`).
- JSONL telemetry (P0.S7). The result type carries latency and tokens so S7 can log them without changing the port.
- A provider factory or registry. There is one provider; selection by config comes when a second exists.

## Decisions

- **Port as an `abc.ABC` with one method, `generate(prompt: str) -> LLMResult`.** `LLMResult` is a frozen dataclass: `text`, `model`, `latency_ms`, `prompt_tokens`, `completion_tokens`. Token counts are `int | None` because not every provider reports them. Alternative: return a bare string. Rejected because latency and tokens are needed by S7 and by evals.
- **Latency measured in the adapter with `time.perf_counter`,** not taken from Ollama's `total_duration`. This is what the caller actually waits for, including network. Alternative: Ollama's reported durations. Rejected as less representative and not available from other providers.
- **`httpx` with `stream: false` on `/api/generate`.** One request, one JSON response, token counts from `prompt_eval_count` and `eval_count`. Alternative: the `ollama` Python package. Rejected to keep the adapter small and the HTTP contract visible; that is the learning goal. `httpx` also supports `MockTransport` for tests.
- **`OllamaLLMClient` takes an `httpx.Client`, base URL and model in its constructor.** Tests pass a mock transport. A `from_settings(AppSettings)` classmethod builds the real one.
- **Single `LLMError` defined in the port module.** The adapter converts `httpx.ConnectError`, `httpx.TimeoutException`, non-2xx responses and malformed JSON into it. The message names the base URL or model. For a 404 it hints at `ollama pull <model>`.
- **CLI default config path is `config.yaml` in the current directory, overridable with `--config`.** P0.S2 deliberately left this choice to the CLI. `ConfigError` and `LLMError` are caught in the command, printed to stderr, and exit with code 1.

- **`llm.think` config flag (default false), sent as `think` to Ollama.** Found during manual verification: `qwen3.5:4b` is a reasoning model and a 3-word prompt took over 100 s with thinking on versus 0.56 s with it off. Adding the field to `LLMSettings` is backward compatible because it has a default.

## Risks / Trade-offs

- **[Risk]** The 30 s default timeout may be too short for a cold model load on 16 GB. **Mitigation:** the timeout is already in config. If the first call times out, raise it in `config.yaml`; the error message mentions the timeout.
- **[Risk]** The placeholder model `llama3.1:8b` may not be what you want to run. **Mitigation:** confirm before implementation; it is a one-line config change.
- **[Trade-off]** No streaming means a long answer shows nothing until done. Acceptable for a learning build; latency is the point being measured.

## Open Questions

- Which chat model should be pulled on the M2 Pro? Carried over from P0.S2; needed before the manual verification step.
