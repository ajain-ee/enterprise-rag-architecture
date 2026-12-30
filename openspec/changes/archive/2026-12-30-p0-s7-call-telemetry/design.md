## Context

Ports and adapters from S4 and S5 already return latency and token counts in `LLMResult` and `EmbeddingResult`. The goal is to persist them without the adapters, ports for models, or business logic knowing about files. In production the same events would flow to OpenTelemetry or a metrics backend, so the destination must be swappable.

## Goals / Non-Goals

**Goals:**
- Every LLM and embed call made through the CLI leaves one line in `results/calls.jsonl`.
- Failed calls are logged too, because a failing call is often the interesting one.
- Logging can never break or slow a command: a write failure is reported through `logging` and swallowed.
- Event contents carry no user or document text.

**Non-Goals:**
- `run_id`, rotation, summaries, or a viewer command.
- Logging the `doctor` model-list call. It is not an LLM or embed call.

## Decisions

- **`TelemetrySink` ABC with `emit(event)` in `rag/ports/telemetry.py`; `TelemetryEvent` is a frozen dataclass.** Fields: `ts` (UTC ISO-8601), `stage` (`llm` or `embed`), `model`, `status` (`ok` or `error`), `latency_ms`, `prompt_tokens`, `completion_tokens`, and `error` (exception class name, no message). Alternative: ad hoc dicts. Rejected for the same reason as elsewhere in the project: typed models over raw dicts.
- **Decorator wrappers, not logging inside adapters.** `InstrumentedLLMClient(inner, sink)` implements `LLMClient`, calls `inner.generate`, and emits. The same pattern applies to `InstrumentedEmbedder`. This keeps adapters provider-only and makes logging work for any future provider. Alternative: log in each adapter. Rejected because every new adapter would repeat it.
- **Latency for successful calls is the adapter's `latency_ms`; for failed calls it is wall time measured by the wrapper.** A failure has no result to read latency from.
- **Wrappers live in `rag/telemetry/`, not in the CLI.** The CLI only decides to wrap. Later code paths (Phase 2 indexing) can reuse them.
- **JSONL sink opens the file in append mode per event, creates parent directories, writes one line with a trailing newline.** Simple and safe enough for one process. Alternative: keep the file handle open. Rejected because it complicates cleanup for no gain at this volume.
- **Write errors are caught (`OSError`) and logged with `logging.warning`.** Telemetry must not turn a working call into a failure.
- **Default path `results/calls.jsonl`, relative to the current directory,** as a module constant read at call time (so tests can redirect it). Not in `config.yaml` yet.
- **Two files, not one.** `calls.jsonl` is high volume and one row per call. `runs.jsonl` will hold low-volume eval run records, so `rag compare` can read it without skipping call rows. This changes the telemetry line in `AGENTS.md`, which named `runs.jsonl`, so that line is updated here.
- **Cloud-portable by design:** a future OpenTelemetry sink replaces `JsonlTelemetrySink` without touching wrappers or callers. No cloud dependency is added now.

## Risks / Trade-offs

- **[Risk]** Relative path means running `rag` from another directory writes to a different `results/`. **Mitigation:** same behaviour as `config.yaml`; revisit if it bites.
- **[Risk]** The file grows without bound. **Mitigation:** about 150 bytes per call and git-ignored; rotation deferred.
- **[Trade-off]** No `run_id` means calls cannot yet be tied to an eval run. P3.S5 adds it.

## Open Questions

- None.
