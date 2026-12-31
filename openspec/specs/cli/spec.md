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
The CLI SHALL provide a `doctor` subcommand that runs the doctor checks and prints one line per check: a green mark for ok, a red mark for fail, and a dim dash for skipped. A failed check SHALL be followed by its fix hint. The command SHALL read `config.yaml` from the current directory unless `--config` names another file, and SHALL exit with code 1 if any check failed and 0 otherwise.

#### Scenario: All checks pass
- **WHEN** a developer runs `uv run rag doctor` on a healthy setup
- **THEN** every check line is marked ok and the exit code is 0

#### Scenario: Missing model is red with the fix
- **WHEN** the configured chat model is not pulled
- **THEN** its line is marked fail, the next line shows `ollama pull <model>`, and the exit code is 1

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

### Requirement: `corpus manifest check` validates the manifest
The CLI SHALL provide `rag corpus manifest check`, which loads the manifest and prints one line per issue as `<file>:<line>  <document_id>  <field>: <message>`. The command SHALL read `corpus/manifest.csv` unless `--manifest` names another file, SHALL exit with code 0 and print a summary of the row count when there are no issues, and SHALL exit with code 1 when any issue exists. With `--files` it SHALL also check that each row's file exists under `data/landing/`. A missing or unreadable manifest SHALL be reported as an issue without a traceback.

#### Scenario: Clean manifest
- **WHEN** a developer runs `uv run rag corpus manifest check` on the committed manifest
- **THEN** the output reports 25 rows and no issues, and the exit code is 0

#### Scenario: Bad status names row and field
- **WHEN** a row's `status` is changed to `actve` and the command runs
- **THEN** a line gives the file line, that row's `document_id` and `status`, and the exit code is 1

#### Scenario: Duplicate and dangling relation both reported
- **WHEN** the file has a duplicate `document_id` and a `relates_to` pointing nowhere
- **THEN** both issues are printed in one run and the exit code is 1

#### Scenario: Missing manifest
- **WHEN** `--manifest` names a file that does not exist
- **THEN** one issue is printed, no traceback appears, and the exit code is 1

