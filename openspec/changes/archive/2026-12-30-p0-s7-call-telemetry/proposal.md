## Why

`rag llm` and `rag embed` print their latency once and then it is gone. Later phases compare pipeline variants on speed and cost as well as quality (rerank latency in Phase 8, chunk-size cost in Phase 6), and that needs a durable record of every model call. P0.S7 writes one line per LLM or embed call to a JSONL file, behind a sink port so a production telemetry backend can replace the file later.

## What Changes

- Add a `TelemetrySink` port and a `TelemetryEvent` type (timestamp, stage, model, status, latency, token counts).
- Add `JsonlTelemetrySink` in `src/rag/telemetry/`, appending one JSON line per event to `results/calls.jsonl`.
- Add `InstrumentedLLMClient` and `InstrumentedEmbedder` wrappers that log each call, successful or failed, and otherwise delegate unchanged.
- Wire the wrappers into `rag llm` and `rag embed`.
- Add `results/` to `.gitignore`.
- Update the telemetry line in `AGENTS.md`: per-call records go to `results/calls.jsonl`, and `results/runs.jsonl` is kept for eval run records (P3.S5).
- Never record prompt, input text, or answer text.

## Capabilities

### New Capabilities

- `telemetry`: the sink port, the JSONL sink, and the instrumented wrappers.

### Modified Capabilities

- `cli`: `llm` and `embed` log their calls.

## Impact

- New files: `src/rag/ports/telemetry.py`, `src/rag/telemetry/` package, tests.
- Modified files: `src/rag/ports/__init__.py`, `src/rag/cli/llm.py`, `src/rag/cli/embed.py`, `.gitignore`, `AGENTS.md`.
- No new dependencies and no config changes.
- Out of scope: a `run_id` field (arrives with the run registry in P3.S5), log rotation, OpenTelemetry or any hosted backend, and reading or summarising the log.
