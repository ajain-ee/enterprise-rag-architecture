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
Each candidate SHALL be processed independently. A `SourceError` during fetch, an `ObjectStoreError` or a `RegistryError` SHALL produce a `failed` fetch event with the reason in `detail`, and a gate rejection SHALL produce a `quarantined` event; in both cases the run SHALL continue with the next candidate. If a fetch event itself cannot be recorded, the run SHALL stop with `RegistryError`.

#### Scenario: One unreadable file among three
- **WHEN** one of three matched files cannot be fetched
- **THEN** the other two are stored, the third is `failed` with a reason, and the result counts `stored=2`, `failed=1`

#### Scenario: One quarantined file among three
- **WHEN** one of three matched files is rejected by a gate
- **THEN** the other two are stored and the result counts `stored=2`, `quarantined=1`

#### Scenario: Every candidate gets exactly one event
- **WHEN** a run processes N candidates
- **THEN** exactly N fetch events are added, one per candidate, whatever the outcomes

### Requirement: Gates run between fetch and store
The ingest step SHALL accept an ordered sequence of gate callables, empty by default. Each gate SHALL receive the matched candidate and its bytes and return either a pass or a rejection carrying a reason code (`QuarantineReason`) and a message. Gates SHALL run after the bytes are fetched and the hash is computed, and before the unchanged check and any write to `raw/`. The first rejection SHALL stop processing of that file: nothing is stored under `raw/` or recorded as a version, the file is quarantined as specified below, and the run continues. With no gates configured, behaviour SHALL be exactly as specified elsewhere in this capability.

#### Scenario: Default has no gates
- **WHEN** ingest runs with the default configuration over a file whose bytes are not a PDF
- **THEN** the file is stored like any other, because no gate is installed

#### Scenario: Rejecting gate blocks the write to raw
- **WHEN** a test gate rejects every file with code `not_pdf`
- **THEN** no object is written under `raw/`, no version is recorded, the outcome is `quarantined`, and the run continues

#### Scenario: Gates run in order and stop at the first rejection
- **WHEN** two gates are installed and the first rejects
- **THEN** the second is not called for that file

### Requirement: Ingest needs a synced registry and never syncs it
The ingest step SHALL read documents from the registry and SHALL NOT read the manifest or write to `documents`. It SHALL NOT create a version for a `document_id` the registry does not hold.

#### Scenario: Ingest leaves intent untouched
- **WHEN** ingest runs
- **THEN** the `documents` rows and their `synced_at` values are identical before and after

### Requirement: Run result summarises what happened
The ingest step SHALL return a result with counts `stored`, `unchanged`, `unregistered`, `quarantined` and `failed`, the number of registry documents with no file, and lists of unregistered names, quarantined items with their reasons, and failed items with their reasons. Counts SHALL match the events recorded in the run.

#### Scenario: Counts match events
- **WHEN** a run stores one file, skips one, finds one unmatched, quarantines one and fails one
- **THEN** the result shows `stored=1`, `unchanged=1`, `unregistered=1`, `quarantined=1`, `failed=1`, and five events are added

### Requirement: Rejected files are quarantined, not versioned
When a gate rejects a file, the ingest step SHALL write the fetched bytes with `put_if_absent` to the key `quarantine/<source>/<document_id>/<sha256>.bin` (`<source>` by the same rule as raw keys, `<sha256>` the lowercase hex hash of the bytes), then record a `quarantined` fetch event with the locator, `document_id`, sha256 and `detail` equal to `"<code>: <message>"`. It SHALL NOT record a version. If `put_if_absent` returns `False` it SHALL NOT overwrite or re-read the object, and SHALL still record the event. If writing the quarantine object raises `ObjectStoreError` the outcome SHALL be `failed` with the error in `detail`, and no `quarantined` event SHALL be recorded.

#### Scenario: Bad file is quarantined
- **WHEN** a matched file is rejected by a gate with code `not_pdf`
- **THEN** the object `quarantine/<source>/<document_id>/<sha256>.bin` holds its exact bytes, no `versions` row exists for it, and one `quarantined` event has `detail` starting `not_pdf:`

#### Scenario: Same bad file again writes nothing new
- **WHEN** ingest runs again on the same rejected bytes
- **THEN** the quarantine object is unchanged, no second object exists, and one more `quarantined` event is recorded

#### Scenario: Different bad bytes do not overwrite
- **WHEN** the file is edited to different bad bytes and ingest runs
- **THEN** both quarantine objects exist under their own hashes

#### Scenario: Corrected file ingests normally
- **WHEN** a quarantined file is replaced with a valid PDF and ingest runs
- **THEN** it is stored as the next `v<N>` (`v1` if the document has no version) and the quarantine object remains

#### Scenario: Valid version is not disturbed by a later bad file
- **WHEN** a document has `v1` and its landed file is replaced with bad bytes
- **THEN** the file is quarantined, `latest_version` is still `v1`, and `raw/.../v1.pdf` is unchanged

#### Scenario: Quarantine write fails
- **WHEN** `put_if_absent` for the quarantine key raises `ObjectStoreError`
- **THEN** the outcome is `failed`, no `quarantined` event is recorded, and the run continues

### Requirement: PDF gates reject non-PDFs with reason codes
The system SHALL provide PDF gates built from a `PdfParser`, run in this order and stopping at the first rejection: (1) `not_pdf` when the bytes do not contain `%PDF` within the first 1024 bytes; (2) `unreadable` when `PdfParser.page_count` raises `PdfError`; (3) `no_pages` when the page count is 0. The gates SHALL apply only to candidates whose `name` ends in `.pdf` (case-insensitive); other candidates SHALL pass. The parser SHALL NOT be called for bytes that fail the sniff.

#### Scenario: HTML renamed pdf
- **WHEN** a file named `rbi/x.pdf` holds HTML bytes
- **THEN** it is quarantined with code `not_pdf` and the parser is not called

#### Scenario: Truncated PDF
- **WHEN** a file named `rbi/x.pdf` holds the first half of a valid PDF
- **THEN** it is quarantined with code `unreadable`

#### Scenario: Parser reports zero pages
- **WHEN** a file named `rbi/x.pdf` passes the sniff and the parser returns a page count of 0
- **THEN** it is quarantined with code `no_pages`

#### Scenario: Zero-page PDF with the pypdfium2 adapter
- **WHEN** a file named `rbi/x.pdf` is a structurally valid PDF whose page tree is empty
- **THEN** it is quarantined with code `unreadable`, because pdfium refuses to open a document without pages

#### Scenario: Valid PDF passes
- **WHEN** a file named `rbi/x.pdf` is a valid one-page PDF
- **THEN** no gate rejects it and it is stored as a version

#### Scenario: Non-PDF name is not gated
- **WHEN** a matched file is named `sec/filing.htm` and holds HTML
- **THEN** the PDF gates pass it and it is stored

#### Scenario: Header after leading bytes
- **WHEN** a valid PDF has a few junk bytes before `%PDF`
- **THEN** the sniff gate passes it

### Requirement: Quarantined outcome needs no registry migration
The registry SHALL accept `quarantined` as a fetch-event outcome in files created by any earlier migration revision, without a new revision.

#### Scenario: Event recorded in a migrated file
- **WHEN** a registry file created by revision `0001` records a `quarantined` event
- **THEN** the event is stored and read back with outcome `quarantined`

