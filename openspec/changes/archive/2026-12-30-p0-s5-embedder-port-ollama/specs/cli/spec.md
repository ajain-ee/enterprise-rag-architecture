## ADDED Requirements

### Requirement: `embed` command prints the vector dimension
The CLI SHALL provide `rag embed "<text>"`, which loads the configuration, embeds the text through the configured `Embedder`, and prints the vector dimension, the model, the latency, and the first five numbers of the vector. It SHALL read `config.yaml` from the current directory unless `--config` names another file.

#### Scenario: Dimension printed
- **WHEN** a developer runs `uv run rag embed "hello"` with Ollama running and `bge-m3` pulled
- **THEN** the output contains the dimension (1024 for `bge-m3`) and the command exits with code 0

#### Scenario: Provider failure
- **WHEN** the embedder raises `EmbedderError` or the config is invalid
- **THEN** the message is printed to stderr, no traceback is shown, and the exit code is 1
