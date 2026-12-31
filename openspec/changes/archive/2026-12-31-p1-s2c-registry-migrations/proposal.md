## Why

P1.S2b creates the registry tables with `CREATE TABLE IF NOT EXISTS` on every open. That can create a table but never change one. Once P1.S3 writes real versions, the registry file stops being disposable (version history is not recoverable from the manifest, per the ADR-0003 amendment), so the first schema change would either lose data or need hand-written SQL on every developer's file. A migration tool fixes this before S3 adds the first change. Decision taken with the user: Alembic.

## What Changes

- Add Alembic as the registry's schema migration tool. Migration scripts live inside the package (`src/rag/core/corpus/migrations/`) and are hand-written SQL, no autogenerate.
- Revision `0001` is the current S2b schema. `Registry` stops running `CREATE TABLE IF NOT EXISTS` and instead upgrades the file to the latest revision when it opens it.
- A file created by S2b (tables present, no `alembic_version`) is adopted by stamping it at `0001`, not recreated.
- Before applying pending migrations to a file that already holds data, copy it to a backup next to it.
- A file whose revision is newer than the code knows is refused with `RegistryError`.
- Add `alembic`, `sqlalchemy` and `duckdb-engine` as runtime dependencies. SQLAlchemy stays inside the migration step; `Registry` keeps querying DuckDB directly.
- Record the decision in ADR-0003 and add story P1.S2c to `PLAN.md` (S2b is also ticked there).

Not in this change: any new table or column (S3 brings the first real migration), a downgrade path beyond what Alembic gives for free, an `rag corpus registry migrate` command, converting `Registry` queries to SQLAlchemy, and dbt.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `corpus-registry`: the schema is created and changed by versioned migrations instead of `CREATE TABLE IF NOT EXISTS`; adds adoption of S2b files, backup before migrating, and refusal of newer schemas.

## Impact

- Code: `src/rag/core/corpus/registry.py` (open path), new `src/rag/core/corpus/migrations/` (env, script template, `0001`). Tests under `tests/core/corpus/`.
- Dependencies: `alembic`, `sqlalchemy`, `duckdb-engine` (runtime). All embedded and local, none cloud-only.
- Docs: ADR-0003 amendment, `PLAN.md`, `docs/data-platform-scope.md` if it lists the stories.
- Later steps: S3 and S7 add their schema changes as new revisions; S8 dbt reads the same file and must ignore `alembic_version`.
