## MODIFIED Requirements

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
