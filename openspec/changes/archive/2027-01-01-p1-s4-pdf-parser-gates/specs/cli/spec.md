## MODIFIED Requirements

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
