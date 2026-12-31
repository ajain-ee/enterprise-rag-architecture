## 1. Fix the seed data (evidence recorded in design.md)

- [x] 1.1 In `corpus/manifest.csv` set `rbi-psl-md-2025` `status` to `active` (RBI page shows no watermark; it supersedes the 2020 directions) and `effective_date` to `2025-04-01` (page: "shall come into effect on April 01, 2025"; the old value was the latest update date)
- [x] 1.2 Set `rbi-digital-lending-guidelines-2022` `effective_date` to `2022-09-02` (PDF: "accepted for immediate implementation")

## 2. Model and loader

- [x] 2.1 Create `src/rag/core/corpus/` with `Status`, `Relation`, `Issuer`, `TermsNote` enums and the `ManifestRow` model with the row-level rules (`""` → absent, id/issuer prefix, date order, URL scheme, filename shape, relation pairing, no self relation)
- [x] 2.2 Add `ManifestIssue` and a loader that checks the header, reads rows with `csv.DictReader`, converts Pydantic errors to issues with file line, `document_id` and field, and returns rows plus issues
- [x] 2.3 Add table checks: unique `document_id` and `filename`, `relates_to` resolves, `supersedes` target not `active`, `superseded` row has a superseder
- [x] 2.4 Add the opt-in file check against `data/landing/` (missing files and unreferenced PDFs)

## 3. CLI

- [x] 3.1 Add `src/rag/cli/corpus.py` with `corpus_app` and nested `manifest_app`; command `check` with `--manifest` and `--files`; print issues, a clean summary, exit 1 on any issue
- [x] 3.2 Register `corpus_app` in `src/rag/cli/app.py` and confirm `uv run rag corpus manifest check --help` works

## 4. Tests

- [x] 4.1 `tests/core/corpus/test_manifest_row.py`: valid row; unknown status; `TBC`; prefix mismatch; `effective_date` before `issue_date`; relation without target; self relation; bad URL scheme
- [x] 4.2 `tests/core/corpus/test_manifest_load.py`: wrong header; duplicate `document_id` with first-occurrence line; dangling `relates_to`; active supersedes target; orphan `superseded`; several issues in one run; the committed seed manifest returns 25 rows and no issues; every `TermsNote` value appears in `corpus/README.md`
- [x] 4.3 `tests/core/corpus/test_manifest_files.py`: missing file and unreferenced PDF with `tmp_path`; default run does not touch the landing directory
- [x] 4.4 `tests/cli/test_corpus_manifest_command.py` with `CliRunner`: clean exit 0; bad status shows line, id and field with exit 1; two issues in one run; missing manifest without traceback

## 5. Docs

- [x] 5.1 In `corpus/README.md` remove the `TBC` wording (column table, the `TBC` section, review step 5), add the `effective_date` convention, and document `rag corpus manifest check` and `--files`
- [x] 5.2 Mark P1.S1b done in `PLAN.md`

## 6. Verify

- [x] 6.1 Break the CSV three ways (unknown status, duplicate id, dangling `relates_to`) and confirm one run reports all three with row and field; restore the file
- [x] 6.2 `uv run pytest`, `uv run validate-agent-context` pass; `uv run rag corpus manifest check` exits 0
