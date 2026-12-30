## ADDED Requirements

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
