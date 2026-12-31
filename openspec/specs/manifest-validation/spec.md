# manifest-validation Specification

## Purpose
TBD - created by archiving change p1-s1b-manifest-contract. Update Purpose after archive.
## Requirements
### Requirement: A typed row model defines a valid manifest row
The system SHALL provide a `ManifestRow` Pydantic model with one field for each of the fourteen manifest columns. `status` SHALL be one of `active`, `superseded`, `withdrawn`, `restricted`. `relation` SHALL be `supersedes`, `amends` or absent. `issuer` SHALL be `RBI` or `CERT-In`. `terms_note` SHALL be `RBI-COPYRIGHT-POLICY` or `CERTIN-TERMS-NO-LICENCE`. `issue_date`, `effective_date` and `retrieved_on` SHALL be ISO 8601 dates. `source_page_url` and `source_pdf_url` SHALL be `http` or `https` URLs. An empty `relation` or `relates_to` cell SHALL be read as absent.

#### Scenario: Valid row loads
- **WHEN** a row with every column in its documented form is validated
- **THEN** a `ManifestRow` is produced with typed dates and enum values

#### Scenario: Unknown status is rejected
- **WHEN** a row has `status` equal to `actve`
- **THEN** validation fails and the issue names the field `status`

#### Scenario: TBC is rejected
- **WHEN** a row has `status` or `effective_date` equal to `TBC`
- **THEN** validation fails and the issue names that field

### Requirement: Row-level rules cover identity, dates and relation shape
`document_id` SHALL be lowercase kebab-case and SHALL start with `rbi-` when `issuer` is `RBI` and with `certin-` when `issuer` is `CERT-In`. `effective_date` SHALL NOT be earlier than `issue_date`. `filename` SHALL be a relative path ending in `.pdf` and containing no `..` segment. `relation` and `relates_to` SHALL both be set or both be absent, and `relates_to` SHALL NOT equal the row's own `document_id`.

#### Scenario: Prefix does not match issuer
- **WHEN** a row has issuer `CERT-In` and `document_id` `rbi-foo-2025`
- **THEN** the issue names the field `document_id`

#### Scenario: Effective date precedes issue date
- **WHEN** a row has `issue_date` 2025-05-08 and `effective_date` 2022-09-02
- **THEN** the issue names the field `effective_date`

#### Scenario: Relation without target
- **WHEN** a row has `relation` `supersedes` and an empty `relates_to`
- **THEN** the issue names the field `relates_to`

#### Scenario: Self relation
- **WHEN** a row's `relates_to` equals its own `document_id`
- **THEN** the issue names the field `relates_to`

### Requirement: Table-level rules cover uniqueness and relations between rows
The loader SHALL reject a file whose header is not exactly the fourteen contract columns in order. `document_id` SHALL be unique and `filename` SHALL be unique. Every `relates_to` SHALL equal the `document_id` of another row. The target of a `supersedes` relation SHALL NOT have `status` `active`. A row with `status` `superseded` SHALL be the `relates_to` target of at least one row whose relation is `supersedes`.

#### Scenario: Duplicate document_id
- **WHEN** two rows share a `document_id`
- **THEN** the issue for the later row names `document_id` and the line of the first occurrence

#### Scenario: Dangling relates_to
- **WHEN** a row's `relates_to` matches no `document_id`
- **THEN** the issue names the row and the field `relates_to`

#### Scenario: Superseded target still active
- **WHEN** row A supersedes row B and B has `status` `active`
- **THEN** the issue names row B and the field `status`

#### Scenario: Superseded with no superseder
- **WHEN** a row has `status` `superseded` and no row supersedes it
- **THEN** the issue names that row and the field `status`

#### Scenario: Wrong header
- **WHEN** the header is missing a column or lists columns out of order
- **THEN** one issue at line 1 reports the header and no row checks run

### Requirement: All issues are collected and carry their location
Validation SHALL report every issue found in one run instead of stopping at the first. Each issue SHALL carry the CSV file line, the `document_id` when readable, the field name and a message.

#### Scenario: Several problems in one file
- **WHEN** a manifest has an unknown status, a duplicate `document_id` and a dangling `relates_to`
- **THEN** three issues are reported, each with its own line and field

#### Scenario: Clean manifest
- **WHEN** the committed seed manifest is validated
- **THEN** no issues are reported and 25 rows are returned

### Requirement: File presence is checked only on request
When file checking is requested, the validator SHALL report each row whose `filename` does not exist under the landing directory, and each `.pdf` under `rbi/` or `certin/` there that no row references. Without the request it SHALL NOT read the landing directory.

#### Scenario: Missing file
- **WHEN** file checking is requested and a row's file is absent
- **THEN** the issue names the row and the field `filename`

#### Scenario: Default run needs no PDFs
- **WHEN** the check runs in a checkout with no `data/landing/`
- **THEN** it completes and reports only manifest issues

