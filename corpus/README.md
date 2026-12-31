# Corpus manifest

`manifest.csv` is the human-curated list of documents in the corpus: what we intend to hold, how the
documents relate, and where each came from. It is committed to git. The PDFs themselves are not (see
`docs/corpus-download-guide.md` for how to fetch them into `data/landing/`).

It records **intent**. Facts the pipeline observes later (hashes, fetch times, page counts) belong to the
registry and lockfile, not here (ADR-0003).

Format: UTF-8, LF line endings, one header row, RFC 4180 quoting, empty string for "not applicable".

## Columns

| Column | Meaning |
|---|---|
| `document_id` | Unique key: lowercase kebab-case, prefixed with the issuer (`rbi-` or `certin-`), e.g. `rbi-psl-md-2025`. |
| `title` | Document title as printed or as given on the issuer's page. |
| `issuer` | `RBI` or `CERT-In`. |
| `filename` | Path relative to `data/landing/`, e.g. `rbi/MDPSL803EE903174E4C85AFA14C335A5B0909.pdf`. |
| `source_page_url` | Issuer's page that links the document (the page to check status on). |
| `source_pdf_url` | Direct PDF URL. RBI's cannot be fetched by script (bot-challenge page); download in a browser. |
| `issue_date` | Date the document was issued, ISO 8601. Taken from page 1 unless listed under *Proxy issue dates* below. |
| `effective_date` | Date the document takes effect, ISO 8601. Use the issue date when the text says it applies immediately or states no other date; never the date a successor took effect, and not a later "updated as on" date. Not earlier than `issue_date`. |
| `version` | Free-text label, not parsed, e.g. `2025`, `v2.0`, `2016-updated-2025-08-14`. |
| `relation` | How this document relates to `relates_to`: `supersedes` (replaces it) or `amends` (changes parts of it). Empty if neither. `withdrawn` is reserved and unused. |
| `relates_to` | The `document_id` of the older or parent document. Empty when `relation` is empty. |
| `status` | `active`, `superseded` (replaced by a newer document that is in this manifest), `withdrawn` (withdrawn by the issuer; any replacement is not in this manifest), `restricted`. A `superseded` row must be the `relates_to` target of a `supersedes` row; the target of a `supersedes` row must not be `active`. |
| `retrieved_on` | Date the PDF was downloaded, ISO 8601. |
| `terms_note` | Key into the table below. |

The relation is recorded on the **newer** document and points to the older one. The older document's `status`
becomes `superseded` (or `withdrawn`, if the issuer withdrew it) once confirmed.

## Checking the file

```
uv run rag corpus manifest check          # validate corpus/manifest.csv
uv run rag corpus manifest check --files  # also check every file exists under data/landing/
```

The check reports every problem in one run as `manifest.csv:<line>  <document_id>  <field>: <message>` and exits 1
if there is any. It checks the file's consistency (vocabularies, dates, unique ids, relation targets), not whether a
`status` is true: `status` and `effective_date` depend on the document's current state on the issuer's site, so a
human confirms them before a row is added.

### How to confirm a row

1. Open `source_page_url`. Check whether the document is current, superseded or withdrawn, and whether a newer
   document replaces it. RBI pages also list amendments and "updated as on" dates.
2. Set `status` to `active`, `superseded`, `withdrawn` or `restricted`. On RBI pages a red diagonal **Withdrawn** watermark over the header means `withdrawn`.
3. Set `effective_date` from the document text (often "with effect from…" or the issue date if none is stated).
4. For rows whose relation is marked below as *inferred*, check that the older and newer documents really
   supersede or amend each other, and correct `relation` / `relates_to` if not.
5. Run `uv run rag corpus manifest check` and fix anything it reports.

### Relation notes (checked 2026-12-31 against the PDFs and RBI pages)

- `rbi-digital-lending-directions-2025` supersedes `rbi-digital-lending-guidelines-2022`: the 2022 page states it has
  been repealed and points to the 2025 Directions.
- `rbi-it-governance-md-2023` supersedes `rbi-nbfc-it-md-2017` **partially**: the 2023 Master Direction's Annex lists the
  2017 framework as "Repealed only for NBFC-Top, Upper and Middle Layer". The manifest records `supersedes` without the
  qualifier; treat the 2017 document as still relevant for lower-layer NBFCs.
- `rbi-kyc-md-2016` supersedes `rbi-kyc-mc-2015` **functionally**: the Master Direction's repeal appendix lists the
  individual KYC circulars the Master Circular consolidated, but does not name the Master Circular
  (`DBR.AML.BC.No.15/14.01.001/2015-16`) itself.
- `rbi-fcra-mc-2015` has no relation row, because a row holds a single relation and the KYC Master Direction's row already
  uses it. The KYC Master Direction's list of circulars "repealed after the issuance of Master Direction" names this FCRA
  circular (`DBR.AML.BC.No.16/14.08.001/2015-16`), and the FCRA obligation was inserted into the Master Direction as para
  55A. Its status is therefore `withdrawn`, even though RBI's page for the circular itself shows no Withdrawn watermark.
  A page's watermark alone is not conclusive; check the newer document's repeal list too.

### Proxy issue dates

The PDFs of the CERT-In FAQ (`certin-directions-faq-2022`) print no issue date and CERT-In's listing shows none either,
so its `issue_date` (2022-05-18) is the PDF's creation date from its metadata. The other documents without a printed
date were confirmed against CERT-In's Guidelines listing (`s2cMainServlet?pageid=GUIDLNVIEW01`), where each has a
`CISG-` identifier and a date (checked 2026-12-31). `certin-infosec-govt-entities-guidelines` was corrected from the
PDF-metadata date to the listed date, 2023-06-29.

The SBOM guidelines are listed as `CISG-2024-02` (2024-10-03), but the PDF is **version 2.0 dated 2025-07-09**: CERT-In
revised the entry in place. The row keeps the v2.0 date and the label `v2.0`; the original publication date is the
listing date.

### Republished documents

RBI republishes some documents under the same page with "updated as on" lines (the KYC and Priority Sector
Lending directions). The row keeps the original issue date and puts the latest update date in `version`. A later
republication will be a new version recorded by the registry (hash) and, if needed, a new manifest row.

## `terms_note` keys

| Key | Meaning | Read on |
|---|---|---|
| `RBI-COPYRIGHT-POLICY` | RBI's copyright policy (`https://www.rbi.org.in/Scripts/Disclaimer.aspx`): material may be reproduced accurately and without modification with acknowledgement of RBI as the source; third-party material is excluded; reproduction does not imply endorsement. | 2026-12-30 |
| `CERTIN-TERMS-NO-LICENCE` | CERT-In's terms of use (`https://www.cert-in.org.in/s2cMainServlet?pageid=TERMSOFUSE`) cover external links and liability and state no reuse licence either way. Do not redistribute. | 2026-12-30 |

This is orientation, not legal advice.

## Registry

`rag corpus registry sync` validates the manifest (same rules as `manifest check`) and loads it into the DuckDB registry at `data/registry.duckdb` (git-ignored; path set by `registry.path` in `config.yaml`, or `--registry`). It is idempotent and never deletes; documents removed from the manifest are reported, not dropped. `rag corpus registry show` lists each document with its latest version number and 12-character hash prefix.

Tables: `documents` (manifest intent, with `manifest_version` and `manifest_status`), `versions` (one row per stored state: `version_no`, `sha256`, `size_bytes`, `object_key`, `created_at`) and `fetch_events` (one row per ingest observation). Only one process can write the file at a time.

**Migrations.** The schema is changed only by Alembic revisions in `src/rag/core/corpus/migrations/versions/`, hand-written SQL via `op.execute`. To change it, copy `0001_s2b_schema.py` as `NNNN_<what>.py`, set `revision` and `down_revision` to the previous id, and write `upgrade()`. Opening the registry applies pending revisions; if the file holds rows it is first copied to `<name>.bak-<old revision>` next to it (git-ignored). A file whose revision this code does not know is refused.
