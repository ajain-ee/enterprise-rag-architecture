## MODIFIED Requirements

### Requirement: Field values follow the documented vocabularies
`issue_date`, `effective_date` and `retrieved_on` SHALL be ISO 8601 dates (`YYYY-MM-DD`), and `effective_date` SHALL NOT be earlier than `issue_date`. `status` SHALL be one of `active`, `superseded`, `withdrawn` or `restricted`. `relation` SHALL be `supersedes`, `amends` or empty. `source_page_url` and `source_pdf_url` SHALL be `http` or `https` URLs. `terms_note` SHALL be a key defined in `corpus/README.md`: `RBI-COPYRIGHT-POLICY` or `CERTIN-TERMS-NO-LICENCE`.

#### Scenario: Dates parse
- **WHEN** each `issue_date`, `effective_date` and `retrieved_on` value is parsed as an ISO date
- **THEN** every value parses and no `effective_date` is earlier than its `issue_date`

#### Scenario: Unknown vocabulary is absent
- **WHEN** the distinct `status` and `relation` values are listed
- **THEN** `status` values are a subset of `active`, `superseded`, `withdrawn`, `restricted` and `relation` values are a subset of `supersedes`, `amends` and the empty string

### Requirement: Columns and vocabularies are documented beside the file
The repository SHALL include `corpus/README.md` that describes each column, the allowed values, the `effective_date` convention (the date the document takes effect; the issue date when the text says it applies immediately or states no other date; never the date a successor took effect), the definition and read date of each `terms_note` key, how a reviewer confirms a row, and the command that checks the file.

#### Scenario: Every column is documented
- **WHEN** `corpus/README.md` is read
- **THEN** each of the fourteen column names appears with a description, every `terms_note` value used in the manifest is defined, and `rag corpus manifest check` is named

## REMOVED Requirements

### Requirement: Judgement fields are flagged until a human confirms them
**Reason**: Every seed row is confirmed and no `TBC` remains. The manifest check rejects `TBC`, so a draft state no longer exists in the contract.
**Migration**: None; no row holds `TBC`. A reviewer confirms a new row against the issuer's page before adding it.
