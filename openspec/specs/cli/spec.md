# cli Specification

## Purpose
TBD - created by archiving change p0-s3-cli-doctor. Update Purpose after archive.
## Requirements
### Requirement: `rag` is an installed command-line entry point
The project SHALL expose a `rag` command, built with Typer, that is runnable through `uv run rag`.

#### Scenario: Help is available
- **WHEN** a developer runs `uv run rag --help`
- **THEN** the command exits with code 0 and the output lists the `doctor` command

### Requirement: `doctor` command runs
The CLI SHALL provide a `doctor` subcommand. In this version it performs no checks.

#### Scenario: Doctor runs and exits cleanly
- **WHEN** a developer runs `uv run rag doctor`
- **THEN** the command prints a message that no checks are implemented yet and exits with code 0

#### Scenario: Unknown command fails
- **WHEN** a developer runs `uv run rag nonexistent`
- **THEN** the command exits with a non-zero code

### Requirement: `llm` command prints a local answer with latency
The CLI SHALL provide `rag llm "<prompt>"`, which loads the configuration, sends the prompt through the configured `LLMClient`, and prints the answer followed by the latency. The command SHALL read `config.yaml` from the current directory unless `--config` names another file.

#### Scenario: Answer and latency are printed
- **WHEN** a developer runs `uv run rag llm "Say hello"` with Ollama running and the model pulled
- **THEN** the answer text is printed, the latency in milliseconds is printed, and the command exits with code 0

#### Scenario: Custom config path
- **WHEN** a developer passes `--config path/to/other.yaml`
- **THEN** that file is loaded instead of `config.yaml`

### Requirement: `llm` reports failures without a traceback
The command SHALL print `ConfigError` and `LLMError` messages to stderr and exit with code 1.

#### Scenario: Provider unavailable
- **WHEN** the client raises `LLMError`
- **THEN** the message is printed to stderr, no Python traceback is shown, and the exit code is 1

#### Scenario: Invalid config
- **WHEN** the config file is invalid or missing
- **THEN** the `ConfigError` message is printed to stderr and the exit code is 1

### Requirement: `embed` command prints the vector dimension
The CLI SHALL provide `rag embed "<text>"`, which loads the configuration, embeds the text through the configured `Embedder`, and prints the vector dimension, the model, the latency, and the first five numbers of the vector. It SHALL read `config.yaml` from the current directory unless `--config` names another file.

#### Scenario: Dimension printed
- **WHEN** a developer runs `uv run rag embed "hello"` with Ollama running and `bge-m3` pulled
- **THEN** the output contains the dimension (1024 for `bge-m3`) and the command exits with code 0

#### Scenario: Provider failure
- **WHEN** the embedder raises `EmbedderError` or the config is invalid
- **THEN** the message is printed to stderr, no traceback is shown, and the exit code is 1

