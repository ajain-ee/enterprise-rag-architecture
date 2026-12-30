# embedder Specification

## Purpose
TBD - created by archiving change p0-s5-embedder-port-ollama. Update Purpose after archive.
## Requirements
### Requirement: Embedder port is provider-neutral
The system SHALL define an `Embedder` abstract base class in `rag.ports` with `embed(texts)` returning an `EmbeddingResult` containing one vector per input text, the model name, latency in milliseconds, and an optional prompt token count. `EmbeddingResult` SHALL expose a `dimension` equal to the length of its vectors.

#### Scenario: One vector per text
- **WHEN** `embed` is called with a list of N texts
- **THEN** the result contains N vectors of equal length and `dimension` equals that length

#### Scenario: Empty input is rejected
- **WHEN** `embed` is called with an empty list
- **THEN** it raises `EmbedderError`

### Requirement: Ollama adapter implements the port
The system SHALL provide `OllamaEmbedder` in `rag.adapters.ollama` that calls Ollama's `/api/embed` endpoint using the configured base URL, `embedder.model`, and timeout.

#### Scenario: Successful embedding
- **WHEN** Ollama returns an `embeddings` array for the input texts
- **THEN** `embed` returns those vectors with the configured model name and measured latency

#### Scenario: Client built from settings
- **WHEN** `OllamaEmbedder.from_settings` is called with loaded `AppSettings`
- **THEN** requests use `ollama.base_url`, `embedder.model`, and `ollama.timeout_seconds`

### Requirement: Provider failures raise EmbedderError
The adapter SHALL raise `EmbedderError` for connection failures, timeouts, non-success statuses, malformed responses, and vector count or length mismatches.

#### Scenario: Ollama not running
- **WHEN** the connection is refused
- **THEN** `embed` raises `EmbedderError` and the message contains the base URL

#### Scenario: Model not pulled
- **WHEN** Ollama responds with HTTP 404
- **THEN** `embed` raises `EmbedderError` and the message contains the model name and `ollama pull`

#### Scenario: Wrong vector count
- **WHEN** Ollama returns a different number of vectors than texts sent
- **THEN** `embed` raises `EmbedderError`

#### Scenario: Malformed response
- **WHEN** the body is not JSON or lacks `embeddings`
- **THEN** `embed` raises `EmbedderError`

