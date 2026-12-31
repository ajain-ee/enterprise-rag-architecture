## Context

The 25 seed PDFs sit in `data/landing/` (git-ignored). ADR-0003 says human-curated intent lives in a committed `corpus/manifest.csv`, while machine-recorded fact (hashes, fetch events) goes into a registry later. This change creates the intent file only. Facts that can be read from the PDFs or from `docs/corpus-download-guide.md` are filled in; two facts that only a human can establish, `status` and `effective_date`, are left as `TBC`. P1.S1b will add the typed `ManifestRow` model and `rag corpus manifest check`, so the format chosen here is the contract that model will encode.

## Goals / Non-Goals

**Goals:**
- One committed CSV that fully describes the 25-document seed set and its relations.
- A stable, readable `document_id` per document that later steps can use as a key.
- A column contract documented next to the file so a reviewer can fill the judgement columns without reading code.

**Non-Goals:**
- A Python model, loader or CLI command (P1.S1b).
- File hashes, page counts or fetch history: those belong to the registry, lockfile and profile (P1.S6, P1.S7, P1.S13).
- Deciding the correct status or effective date for each document; that is a human task tracked in this change.
- Handling a second version of the same document (for example a republished KYC direction). The first re-download will define the multi-version shape.

## Decisions

- **One row per file, key = `document_id`.** Format `<issuer>-<topic>-<kind>-<year>` in lowercase kebab-case (for example `rbi-psl-md-2025`). Readable, stable and unique, and independent of the hash. Alternative: use the sha256 as the key. Rejected: the hash identifies bytes, while the manifest identifies a logical document that may get new bytes later (ADR-0003, four identities).
- **`filename` is the path relative to `data/landing/`** (for example `rbi/128MD66C4DDC….pdf`). It makes matching in P1.S3 an exact lookup and keeps the file portable. Alternative: bare file names. Rejected: the same name could appear under two issuers.
- **Relation vocabulary: `supersedes`, `amends`, empty.** `withdrawn` is reserved from ADR-0003 and unused in the seed set. The relation describes how this row's document relates to `relates_to`: it replaces it (`supersedes`) or changes parts of it (`amends`). The FAQ document does not fit either, so it carries no relation. Alternative: add a `clarifies` value. Deferred: one document does not justify widening the vocabulary yet, and the value can be added in P1.S1b when the model is written.
- **Relation lives on the newer document and points to the older one.** The older document's own `status` shows `superseded` after confirmation. Links go one way so the file has a single source for each relationship.
- **`status` allowed values: `active`, `superseded`, `withdrawn`, `restricted`, plus `TBC`.** `superseded` means a newer document that is in the manifest replaces it; `withdrawn` means the issuer has withdrawn it (for example RBI's red "Withdrawn" watermark) and the replacement, if any, is not in the corpus. The two are kept apart because they are different cases for retrieval evaluation. Added after the first review of RBI's KYC Master Direction page, which shows the watermark. `effective_date` is an ISO date or `TBC`. `TBC` means "a human has not yet confirmed this on the issuer's site". P1.S1b's check will treat `TBC` as an error unless run in an explicit draft mode (decided in that change).
- **Dates are ISO 8601 (`YYYY-MM-DD`).** `issue_date` is read from the first page of the PDF; `retrieved_on` is the download date (2026-12-30). Four CERT-In PDFs (FAQ, Government Entities guidelines, Smart City, Space) print no issue date, so their `issue_date` was first taken from the PDF's creation metadata. Three were then confirmed against CERT-In's Guidelines listing (which shows a date per `CISG-` entry); only the FAQ remains a metadata proxy, documented in `corpus/README.md`. A "republished with updates" RBI document keeps its original issue date, and the update date goes into `version`.
- **`version` is a short free-text label** such as `2025`, `v2.0` or `2016-updated-2025-08-14`. It is not parsed. Alternative: a semantic version. Rejected: regulators do not publish semantic versions.
- **`terms_note` holds a key, not prose:** `RBI-COPYRIGHT-POLICY` or `CERTIN-TERMS-NO-LICENCE`, defined once in `corpus/README.md` with the date they were read. This keeps 25 rows compact and consistent.
- **CSV format:** UTF-8, LF line endings, one header row, RFC 4180 quoting, empty string for "not applicable". Plain CSV was chosen over JSON or YAML so it is diff-friendly in review, opens in any spreadsheet and loads into DuckDB as a dbt seed (P1.S8) without conversion.
- **Facts are extracted once, with a throw-away script.** Titles, issue dates and page-1 identifiers are read with pypdfium2 via `uv run --with pypdfium2` outside the project, so the project dependencies stay unchanged. The script is not committed; the CSV is the artefact.

### Planned rows

| `document_id` | Issuer | Relation → target |
|---|---|---|
| `rbi-kyc-md-2016` | RBI | supersedes → `rbi-kyc-mc-2015` |
| `rbi-kyc-mc-2015` | RBI | none |
| `rbi-kyc-amend-2025-08`, `rbi-kyc-amend-2025-06`, `rbi-kyc-amend-2024-11` | RBI | amends → `rbi-kyc-md-2016` |
| `rbi-psl-md-2020` | RBI | none |
| `rbi-psl-md-2025` | RBI | supersedes → `rbi-psl-md-2020` |
| `rbi-nbfc-it-md-2017` | RBI | none |
| `rbi-it-governance-md-2023` | RBI | supersedes → `rbi-nbfc-it-md-2017` (confirmed; partial, see `corpus/README.md`) |
| `rbi-it-outsourcing-md-2023` | RBI | none |
| `rbi-digital-lending-guidelines-2022` | RBI | none |
| `rbi-digital-lending-directions-2025` | RBI | supersedes → `rbi-digital-lending-guidelines-2022` |
| `rbi-cyber-security-framework-banks-2016` | RBI | none |
| `rbi-fcra-mc-2015` | RBI | none |
| `certin-directions-70b-2022` | CERT-In | none |
| `certin-directions-msme-extension-2022` | CERT-In | amends → `certin-directions-70b-2022` |
| `certin-directions-faq-2022` | CERT-In | none |
| `certin-infosec-govt-entities-guidelines` | CERT-In | none |
| `certin-ai-security-audit-guidelines` | CERT-In | none |
| `certin-sbom-guidelines-v2` | CERT-In | none |
| `certin-msme-elemental-controls` | CERT-In | none |
| `certin-smart-city-guidelines` | CERT-In | none |
| `certin-space-cybersecurity-framework` | CERT-In | none |
| `certin-ai-exploitation-blueprint` | CERT-In | none |
| `certin-rfc2350` | CERT-In | none |

That is 14 RBI and 11 CERT-In rows. The three inferred supersessions were checked on 2026-12-31: Digital Lending 2025 → 2022 is stated on the 2022 page; IT Governance 2023 → NBFC IT 2017 is stated in the 2023 Annex but only for the upper NBFC layers; KYC 2016 → KYC MC 2015 is functional only, since the repeal appendix does not name the Master Circular. A watermark on a document's own page was found not to be conclusive: the FCRA circular has none but is listed as repealed in the KYC Master Direction, so its status is `withdrawn`. One relation per row means that link is not stored.

## Risks / Trade-offs

- **[Risk]** A relation or status is wrong because it was inferred, not read. → `TBC` on `status` and `effective_date`, an explicit "to be confirmed" note on inferred relations in the review task, and a human review task in this change.
- **[Risk]** RBI republishes the KYC direction (same page, new bytes), making this single row stale. → Out of scope here; the registry (P1.S6) records versions by hash, and the manifest gains a second row or a version column when that happens.
- **[Risk]** `TBC` markers leak into later steps that assume clean data. → P1.S1b rejects `TBC` outside draft mode; this change does not run before that check exists.
- **[Trade-off]** Controlled `terms_note` keys are compact but less self-explanatory than prose. → `corpus/README.md` defines them next to the file.
- **[Trade-off]** The file is hand-edited, so typos are possible until P1.S1b validates it. → A one-off verification pass in the tasks checks uniqueness, file existence and relation targets.

## Open Questions

- Should `rag corpus manifest check` treat `TBC` as an error by default or as a warning? Decided in P1.S1b.
- Whether a `clarifies` relation is worth adding for the FAQ document. Decided in P1.S1b.
