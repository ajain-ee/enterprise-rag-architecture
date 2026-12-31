## 1. Folder and column documentation

- [x] 1.1 Create `corpus/` and write `corpus/README.md` describing the fourteen columns, the allowed values, `TBC`, the `terms_note` keys `RBI-COPYRIGHT-POLICY` and `CERTIN-TERMS-NO-LICENCE` (with the 2026-12-30 read date and the source page for each), and the review steps for confirming a row
- [x] 1.2 Confirm `.gitignore` leaves `corpus/manifest.csv` tracked while `data/landing/**/*.pdf` stays ignored (`git check-ignore`)

## 2. Extract facts from the PDFs

- [x] 2.1 With a throw-away script run via `uv run --with pypdfium2` (not committed, no project dependency added), read page 1 of each of the 25 PDFs and note the title, circular or direction number, and issue date
- [x] 2.2 Cross-check each row's source page and PDF URL against `docs/corpus-download-guide.md`; for CERT-In rows use the listing page where the file appears as `source_page_url`

## 3. Write the manifest

- [x] 3.1 Create `corpus/manifest.csv` with the header from the spec and 14 RBI rows, using the `document_id` values in `design.md`, `filename` relative to `data/landing/`, `retrieved_on` 2026-12-30 and the matching `terms_note` key
- [x] 3.2 Add the 11 CERT-In rows the same way
- [x] 3.3 Fill `relation` and `relates_to` for the six supersedes links, the three KYC amendments and the CERT-In MSME extension as listed in `design.md`; leave the FAQ and all other rows empty
- [x] 3.4 Set `status` and `effective_date` to `TBC` on every row; set `version` labels (for example `2025`, `v2.0`, `2016-updated-2025-08-14`)

## 4. Verify the draft

- [x] 4.1 With a one-off script (not committed), check: header order, 25 rows, 14 RBI and 11 CERT-In, unique `document_id`, every `filename` exists and every landed PDF is referenced once, ISO dates parse, `relation` and `status` vocabularies, every `relates_to` resolves, and an empty `relation` has an empty `relates_to`
- [x] 4.2 Open the file in a spreadsheet or with DuckDB (`SELECT * FROM read_csv('corpus/manifest.csv')`) to confirm quoting and encoding are correct
- [x] 4.3 Run `uv run validate-agent-context` and confirm it passes

## 5. Human confirmation (reviewer)

- [x] 5.1 For each RBI row, open `source_page_url` and set `status` (`active`, `superseded`, `withdrawn` or `restricted`; RBI shows a red "Withdrawn" watermark on withdrawn documents) and `effective_date`; check the three inferred supersession links (IT Governance 2023 → NBFC IT 2017, KYC 2016 → KYC 2015, Digital Lending 2025 → 2022)
- [x] 5.2 Do the same for the CERT-In rows using their listing pages
- [x] 5.3 Re-run the verification from 4.1 and confirm no `TBC` remains
