# telemetry Specification

## Purpose
TBD - created by archiving change p0-s7-call-telemetry. Update Purpose after archive.
## Requirements
### Requirement: Telemetry sink port
The system SHALL define a `TelemetrySink` abstract base class in `rag.ports` with `emit(event)`, and a frozen `TelemetryEvent` carrying a UTC timestamp, stage, model, status, latency in milliseconds, optional prompt and completion token counts, and an optional error class name. `TelemetryEvent` SHALL NOT have a field for prompt, input, or answer text.

#### Scenario: Event has no text fields
- **WHEN** the fields of `TelemetryEvent` are inspected
- **THEN** none of them holds prompt, input, or answer text

### Requirement: JSONL sink appends one line per event
The system SHALL provide `JsonlTelemetrySink`, which appends each event as one JSON object on its own line to a file, creating missing parent directories. The default file SHALL be `results/calls.jsonl`.

#### Scenario: Events are appended
- **WHEN** two events are emitted to the same sink
- **THEN** the file contains exactly two lines, each valid JSON with the event's fields

#### Scenario: Parent directory is created
- **WHEN** the target directory does not exist
- **THEN** emitting an event creates it and writes the line

#### Scenario: Write failure does not raise
- **WHEN** the file cannot be written
- **THEN** `emit` logs a warning and returns without raising

### Requirement: Instrumented wrappers log every call
The system SHALL provide `InstrumentedLLMClient` and `InstrumentedEmbedder` that implement the `LLMClient` and `Embedder` ports, delegate to an inner implementation, and emit one event per call with stage `llm` or `embed`.

#### Scenario: Successful call is logged
- **WHEN** the inner client returns a result
- **THEN** the wrapper returns that same result and emits an event with status `ok`, the result's model and latency, and its token counts

#### Scenario: Failed call is logged and re-raised
- **WHEN** the inner client raises an error
- **THEN** the wrapper emits an event with status `error`, the exception class name, and measured wall time, then re-raises the same error

#### Scenario: Sink failure does not affect the call
- **WHEN** the sink raises while the inner call succeeded
- **THEN** the caller still receives the result

