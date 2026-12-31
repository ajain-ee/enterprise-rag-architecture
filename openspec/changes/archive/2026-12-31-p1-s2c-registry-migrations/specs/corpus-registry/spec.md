## MODIFIED Requirements

### Requirement: Registry stores documents, versions and fetch events in a local DuckDB file
The system SHALL provide a `Registry` in `rag.core.corpus` backed by a single DuckDB file. Opening it SHALL create the parent directory and the file when they do not exist, and SHALL bring the schema to the latest migration revision, which includes the three tables (`documents`, `versions`, `fetch_events`). Opening SHALL leave existing data untouched. `:memory:` SHALL be accepted as a path. No DuckDB or SQLAlchemy type SHALL appear in a method signature or return value.

#### Scenario: First open creates the schema
- **WHEN** a `Registry` is opened on a path whose directory does not exist yet
- **THEN** the file exists, the three tables exist, the schema is at the latest revision, and `list_documents()` returns an empty list

#### Scenario: Reopening keeps data
- **WHEN** a document is synced, the registry is closed and opened again on the same path
- **THEN** `list_documents()` still returns that document

#### Scenario: Usable as a context manager
- **WHEN** a `Registry` is used in a `with` block
- **THEN** the file is closed on exit and can be opened by another `Registry` afterwards

## ADDED Requirements

### Requirement: Schema changes are applied by versioned migrations
The registry schema SHALL be created and changed only by ordered migration revisions packaged with the code, and the applied revision SHALL be recorded in the file. Opening a file at an older revision SHALL apply the pending revisions in order. Revision `0001` SHALL produce exactly the tables and columns of the P1.S2b schema.

#### Scenario: Fresh file is at the latest revision
- **WHEN** a `Registry` is opened on a new path
- **THEN** the recorded revision equals the latest packaged revision

#### Scenario: Pending revision is applied without losing data
- **WHEN** a file at an older revision holds a document and a version, and a newer revision is packaged
- **THEN** opening applies the newer revision and the document and version are still readable

#### Scenario: Reopening at head applies nothing
- **WHEN** a `Registry` is opened on a file already at the latest revision
- **THEN** no migration runs and no backup is created

### Requirement: Files created before migrations are adopted
A file that has the P1.S2b tables but no recorded revision SHALL be recorded as revision `0001` without recreating or altering its data, then upgraded as usual. A file that has only some of the three tables and no recorded revision SHALL be rejected with `RegistryError`.

#### Scenario: S2b file is adopted
- **WHEN** a `Registry` is opened on a file built by the P1.S2b schema, with synced documents and no recorded revision
- **THEN** it opens, the recorded revision is `0001` or later, and every document is still present

#### Scenario: Half-built file is rejected
- **WHEN** a file has a `documents` table but no `versions` table and no recorded revision
- **THEN** `RegistryError` is raised and the file is not modified

### Requirement: Data is backed up before it is migrated
When at least one revision is pending and the file already holds rows in any registry table, the system SHALL copy the file to `<name>.bak-<from_revision>` in the same directory before applying a revision. A file with no rows SHALL NOT be backed up.

#### Scenario: Backup before upgrade
- **WHEN** a populated file at an older revision is opened and a newer revision is packaged
- **THEN** a backup file named for the old revision exists next to it and holds the pre-migration data

#### Scenario: Empty file is not backed up
- **WHEN** a new file is opened for the first time
- **THEN** no backup file is created

### Requirement: A schema newer than the code is refused
When the recorded revision is not one of the packaged revisions, opening SHALL raise `RegistryError` naming the path and the revision, and SHALL NOT modify the file.

#### Scenario: Unknown revision
- **WHEN** a file records revision `zz99` that the code does not contain
- **THEN** `RegistryError` is raised, its message contains the path and `zz99`, and the file is unchanged

### Requirement: Migration failures surface as RegistryError
Any Alembic or SQLAlchemy failure while migrating SHALL be raised as `RegistryError` with the original exception as `__cause__`.

#### Scenario: Failing revision
- **WHEN** a packaged revision raises a database error while applying
- **THEN** `RegistryError` is raised with `__cause__` set and no SQLAlchemy exception escapes
