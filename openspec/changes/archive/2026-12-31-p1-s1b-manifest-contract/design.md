## Context

`corpus/manifest.csv` holds 25 confirmed rows and no `TBC`. ADR-0003 says it is validated at load by a typed `ManifestRow`. S1's design deferred three questions to this change: `TBC` handling, a `clarifies` relation, and which checks run by default. The repo has Typer, Pydantic and a `core/` plus `cli/` split but no sub-command groups yet; `corpus manifest check` sets the pattern for `corpus verify` (S7) and `corpus stats` (S13).

## Goals / Non-Goals

**Goals:**
- One command that tells a human exactly which line and field of the CSV is wrong, for all problems at once.
- A model and loader reusable by S3 (match files to rows) and S6 (load into registry).

**Non-Goals:**
- Hashing, registry, fetching, PDF parsing (S3, S6, S7).
- Checking that `status` is *true* against the issuer's site; only a human can do that.
- A draft mode for half-filled rows.
- Multi-version documents; S1 already deferred that.

## Decisions

- **Two layers.** `ManifestRow` validates one row and knows nothing about others. Table checks are plain functions over `list[ManifestRow]` returning issues. Alternative: a Pydantic wrapper model with a `model_validator`. Rejected: it loses per-row line numbers and reports one error blob.
- **Issues are data, not exceptions.** `ManifestIssue(line, document_id, field, message)`; the loader returns `(rows, issues)`. Collect-all follows the "fix the CSV in one pass" need. Row-level Pydantic errors are converted to issues; a row that fails validation is excluded from table checks but its `document_id` is still counted for duplicates when readable.
- **`line` is the CSV file line** (`reader.line_num`, header is 1), so an editor can jump to it. Output format: `manifest.csv:7  rbi-psl-md-2020  status: 'actve' is not one of active, superseded, withdrawn, restricted`.
- **`TBC` is removed, strict only.** Nothing uses it; a draft flag would be a code path and tests for no user. Re-adding it later is a small change.
- **Vocabularies are `StrEnum`s:** `Status`, `Relation`, `Issuer`, `TermsNote`. They carry into S6's DuckDB insert and S9's `accepted_values`. `terms_note` is an enum in code, so the check never parses the README; adding a key means a code change.
- **Empty string means absent.** A `before` validator maps `""` to `None` for `relation` and `relates_to`.
- **Row rules:** `document_id` is lowercase kebab-case and its prefix matches the issuer (`rbi-` for `RBI`, `certin-` for `CERT-In`); `issue_date`, `effective_date`, `retrieved_on` are ISO dates; `effective_date` is not before `issue_date`; URLs are http(s); `filename` is a relative `.pdf` path without `..`; `relation` and `relates_to` are both set or both empty; a row does not relate to itself.
- **Table rules:** header equals the 14 columns in order; `document_id` unique; `filename` unique; every `relates_to` is a `document_id`; the target of a `supersedes` is not `active`; a row with `status: superseded` is the target of some `supersedes`. The superseded rule is one-directional on purpose: of four supersedes targets in the seed data only one is `superseded`, the others are `withdrawn`, so "target must be superseded" would be wrong.
- **No date-order rule between related rows.** A republished document keeps its original `issue_date` (S1), so `newer.issue_date > older.issue_date` would reject legitimate rows.
- **`--files` is opt-in.** It checks each `filename` exists under `data/landing/` (and, with the opt-in, that no PDF there is unreferenced). A fresh clone and CI have no PDFs, so the default must not need them.
- **Placement.** `core/corpus/manifest.py` (model, loader, checks); `cli/corpus.py` defines `corpus_app` with a nested `manifest_app`, registered in `cli/app.py`. The command takes `--manifest` (default `corpus/manifest.csv`) and `--files`.
- **Exit codes.** 0 clean, 1 issues found, Typer's 2 for usage errors. A missing or unreadable manifest file is one issue (line 0), exit 1, no traceback.
- **No `clarifies` relation.** One FAQ row does not justify widening a vocabulary that dbt will also pin (S1 deferred this here; answer: no).
- **`effective_date` convention.** The date the document takes effect; the issue date when the text says "immediate" or states no other date; never the date a successor took effect. Documented in `corpus/README.md`.

## Risks / Trade-offs

- **[Risk]** The check passes but `status` is wrong, as with `rbi-psl-md-2025`. → It only catches inconsistency; the README keeps the human confirmation steps. The orphan-`superseded` rule would have caught this case.
- **[Trade-off]** `TermsNote` as an enum duplicates the README table. → Accepted; a test asserts every enum value appears in `corpus/README.md`, so the two cannot drift silently.
- **[Trade-off]** Vocabularies now live in Python and later in dbt YAML (S9). → Left to S9; duplication is acceptable in a learning build.
- **[Risk]** Fixing the two seed rows changes committed data. → Both are evidenced (RBI page screenshot, PDF text "immediate implementation") and recorded in tasks.

## Open Questions

None blocking.
