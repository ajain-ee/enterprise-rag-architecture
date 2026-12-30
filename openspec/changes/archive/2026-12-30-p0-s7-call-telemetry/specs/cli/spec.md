## ADDED Requirements

### Requirement: Model commands log their calls
`rag llm` and `rag embed` SHALL record each model call through the telemetry sink, so every run appends one line to `results/calls.jsonl`, including calls that fail.

#### Scenario: Successful command logs one line
- **WHEN** a developer runs `uv run rag llm "hello"` successfully
- **THEN** `results/calls.jsonl` gains one line with stage `llm`, status `ok`, the model, and the latency

#### Scenario: Failed command logs an error line
- **WHEN** `uv run rag embed "hello"` fails because Ollama is unreachable
- **THEN** `results/calls.jsonl` gains one line with stage `embed` and status `error`, and the command still exits with code 1

#### Scenario: Text is not logged
- **WHEN** any command logs a call
- **THEN** the line does not contain the prompt, input text, or answer text
