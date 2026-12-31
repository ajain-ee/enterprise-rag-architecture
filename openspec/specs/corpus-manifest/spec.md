# corpus-manifest Specification

## Purpose
TBD - created by archiving change p1-s1-manifest-csv. Update Purpose after archive.
## Requirements

### Requirement: Manifest file is committed with a fixed column contract
The repository SHALL include `corpus/manifest.csv`, tracked by git, encoded as UTF-8 with LF line endings and one header row. The header SHALL contain exactly these columns in this order: `document_id`, `title`, `issuer`, `filename`, `source_page_url`, `source_pdf_url`, `issue_date`, `effective_date`, `version`, `relation`, `relates_to`, `status`, `retrieved_on`, `terms_note`.

#### Scenario: Header matches the contract
- **WHEN** the first line of `corpus/manifest.csv` is read
- **THEN** it lists the fourteen column names above, in order

#### Scenario: Manifest is tracked while PDFs are not
- **WHEN** `git check-ignore` is run for `corpus/manifest.csv` and for a PDF under `data/landing/`
- **THEN** the manifest is not ignored and the PDF is ignored

### Requirement: Manifest covers the seed set exactly once
The manifest SHALL contain one row for each of the 25 seed documents: 14 under `data/landing/rbi/` and 11 under `data/landing/certin/`. Each `document_id` SHALL be unique, lowercase kebab-case, and prefixed with the issuer (`rbi-` or `certin-`). `filename` SHALL be the path relative to `data/landing/`.

#### Scenario: Row count and split
- **WHEN** the manifest rows are counted by `issuer`
- **THEN** there are 25 rows, 14 with issuer `RBI` and 11 with issuer `CERT-In`

#### Scenario: Every row points at a real file
- **WHEN** each row's `filename` is resolved under `data/landing/` in a checkout where the seed PDFs are downloaded
- **THEN** the file exists, and every PDF in `data/landing/rbi/` and `data/landing/certin/` is referenced by exactly one row

#### Scenario: Identifiers are unique
- **WHEN** the `document_id` values are collected
- **THEN** no value appears twice

### Requirement: Field values follow the documented vocabularies
`issue_date` and `retrieved_on` SHALL be ISO 8601 dates (`YYYY-MM-DD`). `effective_date` SHALL be an ISO 8601 date or `TBC`. `status` SHALL be one of `active`, `superseded`, `withdrawn`, `restricted` or `TBC`. `relation` SHALL be `supersedes`, `amends` or empty. `source_page_url` and `source_pdf_url` SHALL be `http` or `https` URLs. `terms_note` SHALL be a key defined in `corpus/README.md`.

#### Scenario: Dates parse
- **WHEN** each `issue_date` and `retrieved_on` value is parsed as an ISO date
- **THEN** every value parses, and every `effective_date` either parses or equals `TBC`

#### Scenario: Unknown vocabulary is absent
- **WHEN** the distinct `status` and `relation` values are listed
- **THEN** `status` values are a subset of `active`, `superseded`, `withdrawn`, `restricted`, `TBC` and `relation` values are a subset of `supersedes`, `amends` and the empty string

### Requirement: Relations are consistent and resolvable
A row with a non-empty `relation` SHALL have a `relates_to` that equals the `document_id` of another row. A row with an empty `relation` SHALL have an empty `relates_to`. The `relation` SHALL be recorded on the newer document and point to the older one.

#### Scenario: Relation targets exist
- **WHEN** every non-empty `relates_to` value is looked up among the `document_id` values
- **THEN** each one matches a row, and no row relates to itself

#### Scenario: Seed relations are present
- **WHEN** the rows for the known pairs are inspected
- **THEN** `rbi-psl-md-2025` supersedes `rbi-psl-md-2020`, `rbi-kyc-md-2016` supersedes `rbi-kyc-mc-2015`, `rbi-digital-lending-directions-2025` supersedes `rbi-digital-lending-guidelines-2022`, `rbi-it-governance-md-2023` supersedes `rbi-nbfc-it-md-2017`, the three KYC amendment circulars amend `rbi-kyc-md-2016`, and `certin-directions-msme-extension-2022` amends `certin-directions-70b-2022`

### Requirement: Judgement fields are flagged until a human confirms them
`status` and `effective_date` SHALL hold the literal `TBC` for a document until a human has confirmed the value against the issuer's site. Facts read directly from the PDF or the download guide SHALL be pre-filled and SHALL NOT be left as `TBC`.

#### Scenario: Unconfirmed rows are visibly flagged
- **WHEN** a row's status has not been confirmed
- **THEN** its `status` and `effective_date` both equal `TBC`

#### Scenario: Confirmation removes the flag
- **WHEN** a human confirms a row
- **THEN** its `status` is one of `active`, `superseded`, `withdrawn` or `restricted` and its `effective_date` is an ISO date

### Requirement: Columns and vocabularies are documented beside the file
The repository SHALL include `corpus/README.md` that describes each column, the allowed values, the meaning of `TBC`, the definition and read date of each `terms_note` key, and how a reviewer confirms a row.

#### Scenario: Every column is documented
- **WHEN** `corpus/README.md` is read
- **THEN** each of the fourteen column names appears with a description, and every `terms_note` value used in the manifest is defined
