## MODIFIED Requirements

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

### Requirement: Run result summarises what happened
The ingest step SHALL return a result with counts `stored`, `unchanged`, `unregistered`, `quarantined` and `failed`, the number of registry documents with no file, and lists of unregistered names, quarantined items with their reasons, and failed items with their reasons. Counts SHALL match the events recorded in the run.

#### Scenario: Counts match events
- **WHEN** a run stores one file, skips one, finds one unmatched, quarantines one and fails one
- **THEN** the result shows `stored=1`, `unchanged=1`, `unregistered=1`, `quarantined=1`, `failed=1`, and five events are added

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

## ADDED Requirements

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
