## ADDED Requirements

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
