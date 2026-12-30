# ADR-0005: Redistribute data-engineering scope across Phases 1, 4 and 5

- Status: Proposed
- Phase: Process amendment (affects Phases 1, 4, 5)
- Date: 2026-12-30
- Changes: none yet

## Context
The original plan made Phase 1 a downloader with a hash, Phase 4 a parsing phase with a cache, and Phase 5 a dbt phase mixing metadata work (versioning, manifest join) with text cleaning. The learning goal is broader: a data-engineering foundation that ports to AWS, Azure or GCP, with RAG-friendly data as the output. `AGENTS.md` says not to skip ahead to later-phase tools and not to rewrite `PLAN.md` without explicit approval; the user gave that approval on 2026-12-30.

## Decision
- **Phase 1 becomes a data platform foundation** for files and metadata: ports, raw store, registry, dbt on the registry, profile, optional orchestration. Registry-level dbt work moves here from Phase 5 (init, seed, staging, registry tests, SCD2, incremental, docs).
- **Phase 4 narrows to parsing**: `PdfParser` with Docling, OCR route, bronze Parquet; the skip-unchanged logic becomes a registry query.
- **Phase 5 narrows to text silver and gold**: header/footer, normalisation, section path, text tests, lineage to the page, reindex from gold.
- **Phase order and numbering stay unchanged** (P2 naive RAG and P3 eval remain between P1 and P4) because `rag compare naive bronze` and `rag compare bronze gold` need the Phase 3 harness and the frozen `naive` baseline, and the Phase 2 failure diary motivates the parsing work.
- Dagster and dlt are time-boxed comparisons inside Phase 1. The plain CLI path must work without them.
- **One small change at a time**, as in Phase 0: each Phase 1 story is its own OpenSpec change and its own commit, and ends with a runnable command or a visible result. (Decided by the user 2026-12-30; milestones 1A to 1F are groupings, not changes.)

## Alternatives considered
- **Renumber so parsing and cleansing come before naive RAG and eval.** Rejected: loses measurement, contaminates the baseline, removes the motivation from the failure diary, and churns tags, story IDs, ADR and memory references.
- **Leave the plan unchanged.** Rejected: leaves the platform lessons (ports, registry, versioning, quality gates) unplanned.
- **A new Phase 1.5.** Rejected: the work is the same learning goal; the user prefers to take the time inside Phase 1.

## Consequences
- Phase 1 is roughly three times its original size (16 stories vs 4). Stopping after any milestone still leaves a coherent, tagged-able state.
- Phase 5 keeps 10 live stories (several lighter, because the dbt project and registry models already exist); one story (SCD2) is marked moved, and `dbt init` moved with a live remainder.
- A process deviation from "do not skip ahead" is recorded here and in the `PLAN.md` banners.
- Memory budget on 16 GB: Dagster is optional and no object-store container is required.
- Follow-up edits once accepted: update `AGENTS.md` ports, `docs/ai-tooling-landscape.md` parser row, `README.md` if it describes the phases.

## Evidence to accept
- Phase 1 reaches `v1-corpus` with registry, dbt build and profile working from the CLI.
- At Phase 4 and Phase 5 start, no story needs scaffolding that Phase 1 was meant to provide.
- Phase reports record what moved and whether the estimate held.
