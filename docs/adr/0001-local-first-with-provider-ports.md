# ADR-0001: Local-first with provider ports

- Status: Accepted
- Phase: 0 — Lab Foundations
- Date: 2026-12-28 (filled in 2026-12-30)
- Changes: `p0-s4-llm-port-ollama`, `p0-s5-embedder-port-ollama`, `p0-s6-doctor-checks`, `p0-s7-call-telemetry`

## Context
- Evals will make hundreds of model calls. Running them locally avoids per-call cost and API keys.
- This is a learning build: we want to see each layer rather than hide it behind a framework.
- Target hardware is an M2 Pro with 16 GB, so models must be small.
- A real deployment would use Bedrock, Azure AI Foundry or Vertex, and queries about compliance may be sensitive. Swapping providers must not touch business logic.

## Decision
**1. Capabilities sit behind ports.** Abstract classes in `src/rag/ports/`, implementations in `src/rag/adapters/<provider>/`. Built so far: `LLMClient`, `Embedder`, `ModelCatalog` (list installed models, used by `doctor`) and `TelemetrySink`. `VectorStore` (P2.S3) and `Reranker` (P8.S1) follow. Provider types and exceptions never leave an adapter, and `rag.ports` imports no provider library (a test enforces this). Config picks the implementation.

**2. Ollama is the first implementation, reached with raw `httpx`.** The adapters call `/api/generate`, `/api/embed` and `/api/tags` directly. One shared helper (`adapters/ollama/_http.py`) makes the call, measures latency with `perf_counter`, and turns every failure into the port's own error (`LLMError`, `EmbedderError`, `CatalogError`). A 404 says `ollama pull <model>`.

**3. Chat model `qwen3.5:4b`, with reasoning off by default.** `llm.think: false` in `config.yaml` is sent as `think` on each generate call, and the timeout is 120 s. Observed on the target machine: a 3-word prompt gave no answer within 100 s on the raw API with default settings, 0.56 s with `think: false`, and 615 ms through `rag llm`. The timings point at the reasoning step, but we did not inspect the hidden reasoning output.

**4. Model calls are recorded through a sink port.** `InstrumentedLLMClient` and `InstrumentedEmbedder` wrap the real clients and emit one event per call, failures included, to `JsonlTelemetrySink` (`results/calls.jsonl`). Events carry stage, model, status, latency and token counts, and never prompt, input or answer text. A failed log write only logs a warning. `results/runs.jsonl` is reserved for eval run records (P3.S5), and the telemetry row in `AGENTS.md` was updated to match.

## Alternatives considered
- **Call Ollama directly everywhere.** No swap point, and every caller would handle Ollama's errors.
- **The `ollama` Python package.** Hides the request and response shapes we want to learn, and is harder to fake in tests. `httpx` gives `MockTransport`.
- **LiteLLM or LangChain wrappers.** Abstract the layer we are studying and add dependencies. Revisit if many providers are needed.
- **Cloud first.** Cost and keys for every eval run, and nothing local to learn from.
- **Leave reasoning on, or only raise the timeout.** A 100x slowdown on trivial prompts, and evals make hundreds of calls.
- **A non-reasoning chat model such as `llama3.1:8b`.** Still possible. Not chosen because `qwen3.5:4b` was already installed and is lighter on 16 GB.
- **One telemetry file with a `type` field.** Call rows would soon outnumber run rows and force `rag compare` to filter.
- **OpenTelemetry or a hosted backend now.** The right shape for production (calls become spans and metrics), but it adds dependencies that need their own ADR. The sink port is the swap point.

## Consequences
- Easier: swapping providers is a new adapter plus a config change. Tests use fakes and never need Ollama. Telemetry backends and the two log files can change or be pruned independently.
- Harder: one extra file per provider and port. We own Ollama's payload shapes, so an API change breaks us, and retries and streaming are not implemented.
- Embeddings from different models are not interchangeable, so switching the `Embedder` means reindexing.
- `think` is an Ollama concept in generic settings. Another provider must ignore or map it.
- Answer quality with reasoning off is unmeasured. Reasoning may help multi-hop or numeric compliance questions. Reopen item 3 if Phase 3 evals show reasoning-on answers are materially better.
- Telemetry has no `run_id` until P3.S5, no rotation, and the path is relative to the current directory. Rows are about 150 bytes.

## Evidence to accept
- `rag doctor` is green against a local Ollama, and red with the fix when a model is missing or Ollama is down (checked live 2026-12-30).
- Changing `llm.model` in `config.yaml` changes the model with no code change. A config naming `llama3.1:8b` gave "model not found", and switching to `qwen3.5:4b` worked.
- Unit tests for all three adapters cover success, token counts present and absent, connection refused, timeout, 404, 500 and malformed bodies.
- Telemetry: one `llm` ok line, one `embed` ok line and one `embed` error line for a dead port, with exit code 1 kept and no text in any line.
