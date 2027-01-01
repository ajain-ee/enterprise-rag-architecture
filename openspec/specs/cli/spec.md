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

### Requirement: `corpus registry sync` loads the manifest into the registry
The CLI SHALL provide `rag corpus registry sync`, which validates the manifest with the same rules as `corpus manifest check`, then creates the registry if needed and syncs the rows. It SHALL read `corpus/manifest.csv` and the configured registry path unless `--manifest` or `--registry` override them. On success it SHALL print the `added`, `updated` and `unchanged` counts, a line with the number of registry documents that are no longer in the manifest when that number is above zero, and exit 0. If the manifest has any issue it SHALL print each issue in the `manifest check` format, exit 1, and SHALL NOT create or modify the registry file.

#### Scenario: First sync of the committed manifest
- **WHEN** a developer runs `uv run rag corpus registry sync` with no registry file
- **THEN** the output reports `added 25`, the file exists, and the exit code is 0

#### Scenario: Second sync is a no-op
- **WHEN** the command runs again unchanged
- **THEN** the output reports `unchanged 25` and `added 0`, and the exit code is 0

#### Scenario: Invalid manifest writes nothing
- **WHEN** a row's `status` is `actve` and the command runs with no registry file
- **THEN** a line gives the file line, `document_id` and `status`, the exit code is 1, and no registry file exists

#### Scenario: Removed row is reported
- **WHEN** a manifest row is deleted after a sync and the command runs again
- **THEN** the output includes a line saying 1 document is no longer in the manifest, and the exit code is 0

### Requirement: `corpus registry show` lists documents with their latest version
The CLI SHALL provide `rag corpus registry show`, which prints one line per document with its `document_id`, `manifest_status`, latest `version_no` and the first 12 characters of the latest hash, using `-` for both when the document has no versions. When the registry file does not exist it SHALL print a message telling the user to run `rag corpus registry sync`, exit 1, and SHALL NOT create the file. Failures SHALL be reported without a traceback.

#### Scenario: Show after sync
- **WHEN** the registry has been synced with the 25-row manifest and no versions
- **THEN** 25 lines are printed, each with `-` for version and hash, and the exit code is 0

#### Scenario: Show with a recorded version
- **WHEN** one version with a known hash has been recorded for a document
- **THEN** that document's line shows `1` and the first 12 characters of the hash

#### Scenario: No registry file yet
- **WHEN** the command runs and the registry file does not exist
- **THEN** the output tells the user to run `rag corpus registry sync`, the exit code is 1, and no file is created

#### Scenario: Locked registry
- **WHEN** another process holds the registry file for writing
- **THEN** one error line mentioning `locked` is printed, no traceback appears, and the exit code is 1

### Requirement: `corpus ingest` stores changed landed files
The CLI SHALL provide `rag corpus ingest`, which loads the configuration, opens the registry at the configured path, builds the configured object store, a drop-folder connector over the configured landing directory and the PDF gates over a pypdfium2 parser, runs the ingest step, and prints one line per candidate (outcome, name, and version or reason code and message) followed by a summary line with the `stored`, `unchanged`, `unregistered`, `quarantined` and `failed` counts and the number of manifest documents with no file. `--config`, `--registry` and `--landing` SHALL override the respective settings. The command SHALL exit 1 if any file failed or was quarantined, if the landing directory cannot be read, or if the registry is missing, and 0 otherwise; unregistered files and documents with no file SHALL NOT change the exit code. Failures SHALL be reported without a traceback.

#### Scenario: First ingest of landed files
- **WHEN** the registry is synced and a developer runs `uv run rag corpus ingest` with matching valid PDFs in the landing directory
- **THEN** each file is printed as stored with `v1`, the summary shows `stored` equal to the number of files and `quarantined 0`, and the exit code is 0

#### Scenario: Second run is a no-op
- **WHEN** the command runs again with unchanged files
- **THEN** every file is printed as unchanged, the summary shows `stored 0`, no new object exists in the store, and the exit code is 0

#### Scenario: Edited file becomes v2
- **WHEN** one landed file is changed to another valid PDF and the command runs again
- **THEN** that file is printed as stored with `v2`, the others as unchanged, and the exit code is 0

#### Scenario: HTML renamed pdf is quarantined
- **WHEN** a landed file named as a manifest `.pdf` holds HTML
- **THEN** it is printed as `quarantined` with `not_pdf` and a message, the summary counts it, a `quarantine/...` object exists, no `raw/` object exists for it, and the exit code is 1

#### Scenario: Truncated PDF is quarantined
- **WHEN** a landed file is a truncated PDF
- **THEN** it is printed as `quarantined` with `unreadable`, and the exit code is 1

#### Scenario: Unregistered file is reported with exit 0
- **WHEN** the landing directory holds a file that no manifest row names
- **THEN** it is printed as unregistered, the summary counts it, and the exit code is 0

#### Scenario: Registry file missing
- **WHEN** the command runs and the registry file does not exist
- **THEN** the output tells the user to run `rag corpus registry sync`, the exit code is 1, and no file is created

#### Scenario: Landing directory missing
- **WHEN** the landing directory does not exist
- **THEN** one error line names the directory, no traceback appears, and the exit code is 1

#### Scenario: A failed file sets the exit code
- **WHEN** one file cannot be stored and the others can
- **THEN** the failed file is printed with its reason, the others are stored, and the exit code is 1

#### Scenario: Locked registry
- **WHEN** another process holds the registry file for writing
- **THEN** one error line mentioning `locked` is printed, no traceback appears, and the exit code is 1

