## Why

`corpus/manifest.csv` (P1.S1) is hand-edited and is the intent file that P1.S3, S6 and S8 build on. Nothing checks it yet, so a typo in `status`, a duplicate `document_id` or a `relates_to` that points nowhere would surface several steps later, far from its cause. A review of the seed rows already found two wrong values (`rbi-psl-md-2025` marked `superseded` with nothing superseding it; the 2022 Digital Lending `effective_date` set to its successor's date) that a check would have caught.

## What Changes

- Add a typed `ManifestRow` Pydantic model, a CSV loader that checks the header, and cross-row checks (duplicate ids, unresolved `relates_to`, status/relation consistency).
- Add `rag corpus manifest check`: prints every issue with file line, `document_id` and field, and exits 1 if any issue exists, 0 otherwise. Opt-in `--files` also checks that each `filename` exists under `data/landing/`.
- Drop `TBC` from the manifest contract. No row uses it; the check is strict and has no draft mode.
- Fix two seed rows found during review: `rbi-psl-md-2025` `status` → `active`; `rbi-digital-lending-guidelines-2022` `effective_date` → `2022-09-02`.
- Update `corpus/README.md`: remove the `TBC` section, state the `effective_date` convention, point to the check command.

## Capabilities

### New Capabilities
- `manifest-validation`: the `ManifestRow` model, loader and cross-row rules that define a valid manifest, and the issue report they produce.

### Modified Capabilities
- `corpus-manifest`: `TBC` is no longer an allowed value; the "judgement fields flagged until confirmed" requirement is removed; vocabularies gain the `terms_note` key set and `effective_date` ordering.
- `cli`: adds the `corpus manifest check` command.

## Impact

- New code: `src/rag/core/corpus/manifest.py`, `src/rag/cli/corpus.py`; `src/rag/cli/app.py` registers the `corpus` group. New tests under `tests/core/corpus/` and `tests/cli/`.
- Data: two cells in `corpus/manifest.csv`. Docs: `corpus/README.md`.
- No new dependencies (Pydantic, Typer and the stdlib `csv` module are already available). No ADR needed: no tool or architecture choice beyond ADR-0003's "validated at load by a typed `ManifestRow`".
- Later steps: S6 loads `ManifestRow` objects into the registry; S9 re-checks the same rules in dbt.
