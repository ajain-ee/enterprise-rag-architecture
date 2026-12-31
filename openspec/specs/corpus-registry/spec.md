# corpus-registry Specification

## Purpose
TBD - created by archiving change p1-s2b-registry. Update Purpose after archive.
## Requirements
### Requirement: Registry stores documents, versions and fetch events in a local DuckDB file
The system SHALL provide a `Registry` in `rag.core.corpus` backed by a single DuckDB file. Opening it SHALL create the parent directory, the file and three tables (`documents`, `versions`, `fetch_events`) when they do not exist, and SHALL leave existing data untouched when they do. `:memory:` SHALL be accepted as a path. No DuckDB type SHALL appear in a method signature or return value.

#### Scenario: First open creates the schema
- **WHEN** a `Registry` is opened on a path whose directory does not exist yet
- **THEN** the file exists, the three tables exist, and `list_documents()` returns an empty list

#### Scenario: Reopening keeps data
- **WHEN** a document is synced, the registry is closed and opened again on the same path
- **THEN** `list_documents()` still returns that document

#### Scenario: Usable as a context manager
- **WHEN** a `Registry` is used in a `with` block
- **THEN** the file is closed on exit and can be opened by another `Registry` afterwards

### Requirement: Manifest sync is an idempotent upsert that never deletes
`sync_manifest(rows)` SHALL insert a `documents` row for each new `document_id`, update a row whose intent columns differ from the manifest, and leave an identical row untouched. It SHALL return a report with `added`, `updated`, `unchanged` counts and `not_in_manifest`, the ids present in the registry but absent from `rows`. It SHALL NOT delete any document or version. The manifest's `version` and `status` SHALL be stored as `manifest_version` and `manifest_status`.

#### Scenario: Load the committed manifest
- **WHEN** `sync_manifest` is called with the 25 rows of `corpus/manifest.csv` on an empty registry
- **THEN** the report shows `added=25`, `updated=0`, `unchanged=0` and `list_documents()` has 25 entries

#### Scenario: Second sync changes nothing
- **WHEN** the same rows are synced again
- **THEN** the report shows `added=0`, `updated=0`, `unchanged=25`, and every `synced_at` value is the same as after the first sync

#### Scenario: Edited intent is updated
- **WHEN** one row's `manifest_status` changes in the manifest and sync runs again
- **THEN** the report shows `updated=1` and that document's `manifest_status` has the new value

#### Scenario: Removed row is reported, not deleted
- **WHEN** a document that has one stored version is missing from the rows passed to `sync_manifest`
- **THEN** its id is in `not_in_manifest`, and its document row and version row are still present

### Requirement: Versions are numbered per document and are append-only
`record_version(document_id, sha256, size_bytes, object_key)` SHALL insert a `versions` row whose `version_no` is one more than the document's highest, or 1 for the first, and SHALL return it as a frozen `VersionRecord`. Allocation and insert SHALL happen in one transaction. No method SHALL update or delete a version. The registry SHALL NOT compare the hash with earlier versions or refuse a repeated hash; that decision belongs to the caller.

#### Scenario: First and second version
- **WHEN** two versions are recorded for the same document
- **THEN** their `version_no` values are 1 and 2

#### Scenario: Numbering is per document
- **WHEN** one version is recorded for each of two documents
- **THEN** both have `version_no` 1

#### Scenario: Same hash is recorded when asked
- **WHEN** the same `sha256` is recorded twice for one document
- **THEN** two rows exist with `version_no` 1 and 2

#### Scenario: Unknown document is rejected
- **WHEN** `record_version` is called for a `document_id` that was never synced
- **THEN** `UnknownDocument` is raised and no row is written

### Requirement: Hash values must be 64 lowercase hex characters
`record_version` and `record_fetch_event` SHALL reject a `sha256` that is not exactly 64 lowercase hexadecimal characters with `ValueError`, and the `versions.sha256` column SHALL carry a length check as well.

#### Scenario: Short hash rejected
- **WHEN** `record_version` is called with `sha256="abc123"`
- **THEN** `ValueError` is raised and no row is written

#### Scenario: Uppercase hash rejected
- **WHEN** `record_version` is called with a 64-character uppercase hex string
- **THEN** `ValueError` is raised

### Requirement: Latest version lookup
`latest_version(document_id)` SHALL return the `VersionRecord` with the highest `version_no`, or `None` when the document has no versions or does not exist. `versions(document_id)` SHALL return all versions ordered by `version_no`.

#### Scenario: No versions yet
- **WHEN** a synced document has no recorded versions
- **THEN** `latest_version` returns `None`

#### Scenario: Latest after two versions
- **WHEN** versions 1 and 2 are recorded
- **THEN** `latest_version` returns version 2 with its hash, size, object key and creation time

#### Scenario: Round trip of a version
- **WHEN** a version is recorded and then read back with `latest_version`
- **THEN** the returned record equals the one `record_version` returned

### Requirement: Fetch events record every ingest observation
`record_fetch_event(...)` SHALL insert a `fetch_events` row with a locator, a `FetchOutcome` (`stored`, `unchanged`, `unregistered`, `failed`) and a time, plus optional `document_id`, `version_no`, `sha256` and `detail`. An event with no `document_id` SHALL be accepted. Events SHALL NOT be updated or deleted.

#### Scenario: Unregistered file has no document
- **WHEN** an event with outcome `unregistered`, a locator and no `document_id` is recorded
- **THEN** it is stored and can be read back with `document_id` empty

#### Scenario: Stored event links to a version
- **WHEN** an event with outcome `stored`, a `document_id`, `version_no=1` and a hash is recorded
- **THEN** reading events returns it with those values

### Requirement: Time comes from an injectable clock
The `Registry` SHALL take a clock callable that returns a timezone-aware UTC `datetime`, defaulting to the current time, and SHALL use it for `synced_at`, `created_at` and `occurred_at`.

#### Scenario: Fixed clock
- **WHEN** a registry is built with a clock that always returns 2026-01-01T00:00:00Z and a version is recorded
- **THEN** the version's `created_at` is that instant

### Requirement: Failures surface as RegistryError
Registry failures SHALL raise `RegistryError`, with the DuckDB exception preserved as `__cause__`. `UnknownDocument` SHALL be a subclass of `RegistryError`. A file locked by another process SHALL produce a `RegistryError` whose message contains the path and the word `locked`. No DuckDB exception type SHALL escape.

#### Scenario: Locked file
- **WHEN** a second `Registry` is opened on a file that another open `Registry` in a separate process holds for writing
- **THEN** `RegistryError` is raised, its message contains the path and `locked`, and `__cause__` is set

#### Scenario: Corrupt file
- **WHEN** a `Registry` is opened on a file that is not a DuckDB database
- **THEN** `RegistryError` is raised with the original exception as `__cause__`

