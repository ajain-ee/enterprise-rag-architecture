# corpus-ingest Specification

## Purpose
TBD - created by archiving change p1-s3-ingest-drop-folder. Update Purpose after archive.
## Requirements
### Requirement: Ingest stores only changed bytes as the next readable version
The ingest step SHALL, for each candidate matched to a registry document, compute the lowercase hex sha256 of the fetched bytes and compare it with the hash of `latest_version(document_id)`. When the document has no version, or the hash differs, it SHALL store the bytes under the object key `raw/<source>/<document_id>/v<N>.<ext>`, where `N` is the latest `version_no` plus one (or 1), `<source>` is the document issuer lowercased with non-alphanumeric characters removed (`rbi`, `certin`), and `<ext>` is the lowercased suffix of the manifest `filename` without its dot. It SHALL then record the version in the registry and a `stored` fetch event. When the hash equals the latest hash it SHALL NOT call `put` or `put_if_absent`, SHALL NOT record a version, and SHALL record an `unchanged` fetch event.

#### Scenario: First ingest of a file
- **WHEN** a landed file matching a manifest row is ingested and the document has no version
- **THEN** the object exists under `raw/<source>/<document_id>/v1.pdf`, a `versions` row has `version_no` 1 with the file's sha256, size and that key, and one `stored` event exists

#### Scenario: Second run changes nothing
- **WHEN** ingest runs again over the same unchanged folder
- **THEN** no object is written, `versions` has the same rows, and each file has one more event with outcome `unchanged`

#### Scenario: File edited in place becomes v2
- **WHEN** the landed file's bytes change and ingest runs again
- **THEN** `v2.pdf` exists with the new bytes, `latest_version` is 2 with the new hash, and `get` of the `v1` key still returns the original bytes

#### Scenario: Reverting to earlier bytes is a new version
- **WHEN** a file goes from bytes A to bytes B to bytes A again, with ingest after each change
- **THEN** three versions exist, and the third has the same hash as the first but its own key `v3`

#### Scenario: Empty file is stored
- **WHEN** a matched file has zero bytes
- **THEN** it is stored as a version with `size_bytes` 0 and the sha256 of empty input

### Requirement: Candidates are matched to documents by manifest filename
The ingest step SHALL match a candidate to a registry document when the candidate `name` equals the document's `filename` exactly. The match SHALL be case-sensitive and SHALL use no fuzzy or partial rule. A candidate with no matching document SHALL NOT be stored, SHALL NOT be passed through the gates, and SHALL produce an `unregistered` fetch event with no `document_id` and its locator. Registry documents with no candidate SHALL be counted in the run result as missing files and SHALL NOT be an error.

#### Scenario: Unmatched file is reported and not stored
- **WHEN** the folder holds `rbi/unknown.pdf` that no manifest row names
- **THEN** nothing is stored for it, an `unregistered` event is recorded with its locator and no `document_id`, and the run result lists it

#### Scenario: Case difference is not a match
- **WHEN** the folder holds `rbi/A.PDF` and the manifest names `rbi/a.pdf`
- **THEN** the file is `unregistered` and the manifest document counts as missing

#### Scenario: Manifest rows without files are counted
- **WHEN** 25 documents are synced and the folder holds 3 matching files
- **THEN** the run result reports 22 documents with no file, and the run does not fail because of it

#### Scenario: Manifest not synced yet
- **WHEN** the registry has no documents and the folder holds files
- **THEN** every file is `unregistered`, and the run result makes clear that no documents are registered

### Requirement: Bytes are written before the registry row, and an interrupted run heals
The ingest step SHALL write the object with `put_if_absent` and SHALL record the version only after the object is in place. If `put_if_absent` returns `False`, it SHALL read the existing object and compare its sha256 with the incoming hash. If they are equal it SHALL adopt the object: record the version for that key without writing, and record a `stored` event whose `detail` says the object was adopted. If they differ it SHALL record a `failed` event naming the key, SHALL NOT record a version, and SHALL NOT overwrite the object. The recorded `version_no` SHALL equal the `N` used in the key; if it does not, the file SHALL be `failed` and the event SHALL say so.

#### Scenario: Crash after put, before record
- **WHEN** `v2.pdf` was written but the process stopped before the version row was recorded, and ingest runs again on the same bytes
- **THEN** no second write happens, a version row for `v2` is recorded with the object's hash, and a `stored` event with an adoption detail is recorded

#### Scenario: Conflicting object at the next key
- **WHEN** an object already exists at the next version key with different bytes than the incoming file
- **THEN** the file's outcome is `failed`, no version is recorded, the existing object is unchanged, and the event detail names the key

#### Scenario: Registry failure after the put
- **WHEN** recording the version raises `RegistryError` after the object is written
- **THEN** the file's outcome is `failed`, no version row exists for it, and the stored object remains in place

#### Scenario: No registry row ever points at a missing object
- **WHEN** `put_if_absent` raises `ObjectStoreError`
- **THEN** no version is recorded, the outcome is `failed`, and the event detail carries the error message

### Requirement: One file's failure does not stop the run
Each candidate SHALL be processed independently. A `SourceError` during fetch, an `ObjectStoreError`, a `RegistryError`, or a gate rejection SHALL be recorded as a `failed` fetch event with the reason in `detail` and the run SHALL continue with the next candidate. The run result SHALL count outcomes by kind and list failed items with their reasons. If the fetch event itself cannot be recorded, the run SHALL stop with the `RegistryError`.

#### Scenario: One unreadable file among three
- **WHEN** one of three matched files cannot be fetched
- **THEN** the other two are stored, the third has a `failed` event with the reason, and the result counts `stored=2`, `failed=1`

#### Scenario: Every candidate has exactly one event
- **WHEN** a run processes N candidates
- **THEN** exactly N fetch events are added, one per candidate, whatever the outcomes

### Requirement: Gates run between fetch and store
The ingest step SHALL accept an ordered sequence of gate callables, empty by default. Each gate SHALL receive the matched candidate and its bytes and return either a pass or a rejection with a reason. Gates SHALL run after the bytes are fetched and the hash is computed, and before the unchanged check writes anything. The first rejection SHALL stop processing of that file: nothing is stored or recorded as a version, a `failed` event is recorded with the gate's reason in `detail`, and the run continues. With no gates configured, behaviour SHALL be exactly as specified above.

#### Scenario: Default has no gates
- **WHEN** ingest runs with the default configuration over a file whose bytes are not a PDF
- **THEN** the file is stored like any other, because no gate is installed

#### Scenario: A rejecting gate blocks the write
- **WHEN** a test gate rejects every file with reason `not-a-pdf`
- **THEN** no object is written, no version is recorded, the event has outcome `failed` with `not-a-pdf` in its detail, and the run continues

#### Scenario: Gates run in order and stop at the first rejection
- **WHEN** two gates are installed and the first rejects
- **THEN** the second is not called for that file

### Requirement: Ingest needs a synced registry and never syncs it
The ingest step SHALL read documents from the registry and SHALL NOT read the manifest or write to `documents`. It SHALL NOT create a version for a `document_id` the registry does not hold.

#### Scenario: Ingest leaves intent untouched
- **WHEN** ingest runs
- **THEN** the `documents` rows and their `synced_at` values are identical before and after

### Requirement: Run result summarises what happened
The ingest step SHALL return a result with counts for `stored`, `unchanged`, `unregistered` and `failed`, the number of registry documents with no file, and the lists of unregistered names and failed items with reasons. Counts SHALL match the events recorded in that run.

#### Scenario: Counts match events
- **WHEN** a run stores one file, skips one, finds one unmatched and fails one
- **THEN** the result shows `stored=1`, `unchanged=1`, `unregistered=1`, `failed=1`, and four events were added

