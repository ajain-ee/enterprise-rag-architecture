## ADDED Requirements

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
