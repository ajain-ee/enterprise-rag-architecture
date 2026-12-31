## Why

Phase 1 turns a folder of PDFs into a governed corpus, but a PDF cannot say whether it is active or superseded, which document it replaces, or where it came from. That knowledge is human judgement and has to be written down once, in a file every later step reads: the connector (P1.S3) matches files to it, the registry (P1.S6) loads it, dbt (P1.S8) uses it as a seed, and Phase 3's "superseded trap" questions depend on its `supersedes` links. The 25 seed documents are already downloaded into `data/landing/`, so the manifest is the next piece and it blocks the rest of Phase 1.

## What Changes

- Add `corpus/manifest.csv`, committed to git and kept apart from the git-ignored `data/` tree, with one row per seed document (14 RBI, 11 CERT-In).
- Use these columns: `document_id`, `title`, `issuer`, `filename`, `source_page_url`, `source_pdf_url`, `issue_date`, `effective_date`, `version`, `relation`, `relates_to`, `status`, `retrieved_on`, `terms_note`.
- Pre-fill every field that can be read from the PDFs or from `docs/corpus-download-guide.md`: title, issuer, filename, URLs, issue date, version, relations, retrieval date and the terms note.
- Mark `status` and `effective_date` on each row as **to be confirmed by a human** (a `TBC` marker), because they depend on each document's current state on RBI's or CERT-In's site, which cannot be determined from the files alone.
- Record the supersedes and amends relations that the planning identified: PSL 2020 → 2025, NBFC IT 2017 → IT Governance 2023, KYC Master Circular 2015 → KYC Master Direction 2016, Digital Lending 2022 → 2025, three KYC circulars amend the KYC Master Direction, and the CERT-In MSME extension amends the 70B Directions.
- Add `corpus/README.md` documenting each column, the allowed values, and the human-confirmation workflow.
- No code changes. The typed `ManifestRow` model and `rag corpus manifest check` are the next change (P1.S1b).

## Capabilities

### New Capabilities

- `corpus-manifest`: The committed `corpus/manifest.csv` file, its column contract, and the content guarantees for the 25-document seed set.

### Modified Capabilities

- None.

## Impact

- New files: `corpus/manifest.csv`, `corpus/README.md`.
- No code, CLI, dependency or config changes; `uv.lock` is untouched.
- `.gitignore` already ignores `*.pdf` but not CSVs, so the manifest is tracked. `data/` contents stay untracked.
- P1.S1b will validate this file with a Pydantic model; the `TBC` markers are expected to be accepted by that model only in a clearly flagged "draft" state, or resolved by the human before then.
- Follows ADR-0003 (corpus scope and storage model).
