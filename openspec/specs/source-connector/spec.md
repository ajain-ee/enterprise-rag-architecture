# source-connector Specification

## Purpose
TBD - created by archiving change p1-s3-ingest-drop-folder. Update Purpose after archive.
## Requirements
### Requirement: SourceConnector port is read-only and provider-agnostic
The system SHALL provide a `SourceConnector` abstract class in `rag.ports` with `discover()` and `fetch(candidate)`. `discover()` SHALL return a list of `Candidate` values, each with a `locator` (a string that identifies the item in its source), a `name` (a `/`-separated path relative to the source root, used for matching to the manifest), a `size_bytes` and an optional `modified_at`. `fetch(candidate)` SHALL return a `FetchedItem` holding the `data` as `bytes` and a `headers` mapping of `str` to `str`. A connector SHALL NOT write to the object store or the registry, and no signature or return value SHALL contain a provider-specific type.

#### Scenario: Discover returns plain values
- **WHEN** `discover()` is called on a connector with two items
- **THEN** it returns two `Candidate` values with `locator`, `name` and `size_bytes` set, and no provider type appears in them

#### Scenario: Fetch returns bytes and headers
- **WHEN** `fetch` is called with a candidate returned by `discover()`
- **THEN** the result has `data` of type `bytes` and `headers` as a `str` to `str` mapping

### Requirement: Source failures surface as SourceError
Connector failures SHALL raise `SourceError`, with the provider exception preserved as `__cause__`. `SourceNotFound` SHALL be a subclass of `SourceError`, raised by `fetch` when the item no longer exists. A failure SHALL NOT be reported as an empty result.

#### Scenario: Item vanished between discover and fetch
- **WHEN** a candidate's file is deleted after `discover()` and `fetch` is called
- **THEN** `SourceNotFound` is raised and `__cause__` is the underlying `OSError`

#### Scenario: Unreadable source root
- **WHEN** the connector's root directory does not exist and `discover()` is called
- **THEN** `SourceError` is raised and its message contains the path

### Requirement: Drop-folder connector lists files under a root directory
The system SHALL provide `DropFolderConnector` in `rag.adapters.dropfolder`, built with a root directory. `discover()` SHALL walk the root recursively and return one candidate per regular file, with `name` set to the POSIX-style path relative to the root, `locator` set to the absolute path, `size_bytes` from the file, and `modified_at` from the file's modification time as a timezone-aware UTC datetime. Results SHALL be sorted by `name`. Hidden files and directories (any path segment starting with `.`) SHALL be skipped. A path that resolves outside the root SHALL NOT be read. `fetch` SHALL return the file's bytes and a headers mapping that is empty apart from optional `Last-Modified` derived from the modification time.

#### Scenario: Nested files get relative names
- **WHEN** the root holds `rbi/a.pdf` and `certin/b.pdf`
- **THEN** `discover()` returns candidates named `certin/b.pdf` and `rbi/a.pdf`, in that order

#### Scenario: Hidden files are skipped
- **WHEN** the root holds `.DS_Store`, `rbi/.hidden.pdf` and `rbi/a.pdf`
- **THEN** only `rbi/a.pdf` is returned

#### Scenario: Empty root
- **WHEN** the root exists and holds no files
- **THEN** `discover()` returns `[]`

#### Scenario: Symlink pointing outside the root
- **WHEN** a file inside the root is a symlink to a file outside it
- **THEN** it is not returned by `discover()`

#### Scenario: Fetch returns exact bytes
- **WHEN** `fetch` is called for a candidate whose file contains `b"%PDF-1.4 ..."`
- **THEN** `data` equals those bytes exactly and no content is altered or decoded

#### Scenario: The connector does not modify the folder
- **WHEN** `discover()` and `fetch` run over a folder
- **THEN** no file in it is created, changed, moved or deleted

