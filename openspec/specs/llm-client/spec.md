# llm-client Specification

## Purpose
TBD - created by archiving change p0-s4-llm-port-ollama. Update Purpose after archive.
## Requirements
### Requirement: LLMClient port is provider-neutral
The system SHALL define an `LLMClient` abstract base class in `rag.ports` with a `generate(prompt)` method that returns an `LLMResult` containing the answer text, model name, latency in milliseconds, and prompt and completion token counts. The port module SHALL NOT import any provider library.

#### Scenario: Result carries text and latency
- **WHEN** `generate` is called on any `LLMClient` implementation
- **THEN** the returned `LLMResult` has non-empty `text`, a `model` string, and a `latency_ms` value greater than or equal to zero

#### Scenario: Token counts are optional
- **WHEN** a provider does not report token counts
- **THEN** `prompt_tokens` and `completion_tokens` are `None` and no error is raised

### Requirement: Ollama adapter implements the port
The system SHALL provide `OllamaLLMClient` in `rag.adapters.ollama` that calls Ollama's `/api/generate` endpoint without streaming, using the configured base URL, model, and timeout.

#### Scenario: Successful generation
- **WHEN** Ollama returns a response with text and `eval_count` fields
- **THEN** `generate` returns an `LLMResult` with that text, the configured model, measured latency, and the token counts from the response

#### Scenario: Thinking is off by default
- **WHEN** `llm.think` is not set to true in config
- **THEN** the request body contains `"think": false`, so reasoning models answer without hidden thinking tokens

#### Scenario: Client built from settings
- **WHEN** `OllamaLLMClient.from_settings` is called with loaded `AppSettings`
- **THEN** requests go to `ollama.base_url` using `llm.model` and `ollama.timeout_seconds`

### Requirement: Provider failures raise LLMError
The adapter SHALL raise `LLMError` for connection failures, timeouts, non-success HTTP statuses, and malformed responses. Provider-specific exception types SHALL NOT escape the adapter.

#### Scenario: Ollama not running
- **WHEN** the connection to the base URL is refused
- **THEN** `generate` raises `LLMError` and the message contains the base URL

#### Scenario: Timeout
- **WHEN** the request exceeds the configured timeout
- **THEN** `generate` raises `LLMError` and the message mentions the timeout

#### Scenario: Model not pulled
- **WHEN** Ollama responds with HTTP 404
- **THEN** `generate` raises `LLMError` and the message contains the model name and `ollama pull`

#### Scenario: Malformed response
- **WHEN** the response body is not JSON or lacks the `response` field
- **THEN** `generate` raises `LLMError`

