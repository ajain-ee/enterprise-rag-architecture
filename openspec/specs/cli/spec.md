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

