## 1. Port

- [x] 1.1 Create `src/rag/ports/telemetry.py` with `TelemetryEvent` and `TelemetrySink`; export from `rag.ports`

## 2. Telemetry package

- [x] 2.1 Create `src/rag/telemetry/jsonl.py` with `JsonlTelemetrySink` and `default_sink()` using `results/calls.jsonl`
- [x] 2.2 Create `src/rag/telemetry/instrumented.py` with `InstrumentedLLMClient` and `InstrumentedEmbedder`
- [x] 2.3 Export the public names from `rag.telemetry`

## 3. CLI wiring and housekeeping

- [x] 3.1 Wrap the clients in `rag llm` and `rag embed` with the default sink
- [x] 3.2 Add `results/` to `.gitignore`
- [x] 3.3 Update the telemetry line in `AGENTS.md` (`calls.jsonl` per call, `runs.jsonl` for eval runs)

## 4. Tests

- [x] 4.1 Sink tests: append two lines, create parent directory, write failure swallowed, no text fields in the event
- [x] 4.2 Wrapper tests: ok event with tokens, error event re-raised, sink failure ignored, for both LLM and embed
- [x] 4.3 CLI tests: a successful command and a failed command each write one line, and the prompt text is absent

## 5. Verification

- [x] 5.1 Run `uv run pytest` and confirm all tests pass
- [x] 5.2 Run `uv run rag llm "hello"` and `uv run rag embed "hello"` and confirm two lines in `results/calls.jsonl`
- [x] 5.3 Run one command against a wrong port and confirm an `error` line and exit code 1
- [x] 5.4 Run `git status` and confirm `results/` is ignored
- [x] 5.5 Run `uv run validate-agent-context` and confirm it passes
