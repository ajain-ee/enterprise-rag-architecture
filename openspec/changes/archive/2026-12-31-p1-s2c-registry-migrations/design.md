## Context

P1.S2b (archived) ships `Registry` with a `_SCHEMA` string run through `CREATE TABLE IF NOT EXISTS` on every open. Design.md of S2b listed schema migrations as a non-goal because the file looked regenerable. That holds for `documents` only; `versions` and `fetch_events` are not recoverable from the manifest. S3 is the first story likely to need a column change, so the mechanism must exist before it.

Constraints: local single-user DuckDB file; `Registry` takes `:memory:` in tests; the module returns no DuckDB types; AGENTS.md says no cloud-only dependencies and ADRs for tool choices.

## Goals / Non-Goals

**Goals:**
- Ordered, reviewable schema changes that apply to an existing file without losing data.
- Existing S2b files keep working.
- A schema newer than the code is never silently downgraded or corrupted.
- No change to the `Registry` public API.

**Non-Goals:**
- New tables or columns.
- Autogenerate or SQLAlchemy ORM models.
- A CLI migrate command (migration is automatic on open).
- Multi-process migration coordination beyond DuckDB's single writer.

## Decisions

**1. Alembic, hand-written SQL revisions.** The user chose Alembic. There are no SQLAlchemy models, so autogenerate has nothing to compare against; each revision calls `op.execute("...")` with DuckDB SQL. Alternatives: a hand-rolled `schema_version` table with an ordered SQL list (about 30 lines, no dependency; the cheapest option) and dbmate or yoyo (lighter tools). Rejected in favour of the tool the user wants to learn and that is the common industry answer.

**2. Packaged scripts, programmatic config.** Scripts live in `src/rag/core/corpus/migrations/` so they ship with the package. `Registry` builds an Alembic `Config` in code (script location from the package path); there is no repo-root `alembic.ini`. Alternative: `alembic.ini` at the root; rejected because it would hard-code a database URL that the config system already owns.

**3. Revision `0001` is the S2b schema, verbatim.** Same tables, columns, constraints, FK and `fetch_event_seq` sequence as the current `_SCHEMA`. Table and column names do not change, so dbt can keep treating them as a stable source.

**4. `Registry` upgrades on open.** Opening runs "upgrade to head" before the `Registry` connection is used. Local single-user tool, so automatic is acceptable and avoids a forgotten step. `show` on an existing file also upgrades it; `show` on a missing file still does not create one (unchanged from S2b).

**5. Adoption of S2b files.** If `documents` exists and `alembic_version` does not, the file is stamped `0001` and then upgraded. Before stamping, check that the three expected tables exist; if only some do, raise `RegistryError` (a half-built file is not guessed at).

**6. Backup before migrating data.** If at least one revision is pending and any of `documents`, `versions` or `fetch_events` has rows, copy the file to `<name>.bak-<from_revision>` first. A brand-new or empty file is not backed up. Reason: version history cannot be rebuilt from the manifest. Alternative: no backup, rely on git-ignored regenerability; rejected for the reason above. Backups are git-ignored (`data/registry.duckdb*` already covers the suffix pattern after we widen the ignore).

**7. Newer schema is refused.** If `alembic_version` holds a revision the packaged scripts do not contain, raise `RegistryError` naming the path and revision. The file is left untouched.

**8. SQLAlchemy stays inside the migration step; same-file access is spiked.** DuckDB allows one write connection per file per process family, and `:memory:` is per connection, so Alembic's SQLAlchemy engine and `Registry`'s own `duckdb` connection cannot be two independent connections. Plan: run migrations first on an engine that is disposed before `Registry` opens its connection; for `:memory:` hand Alembic the same underlying connection through the engine's `creator`. This is the first task (spike). If `duckdb-engine` or Alembic cannot run `alembic_version` DDL cleanly (known rough edges: sequence defaults and non-transactional DDL), fall back to: tests use file paths under `tmp_path` instead of `:memory:`, or, failing that, Alembic's `op.execute` runs through a thin raw-connection adapter. Record the outcome here.

**9. Errors.** Alembic and SQLAlchemy exceptions are caught at the open boundary and re-raised as `RegistryError` with `from err`, so no SQLAlchemy type escapes, matching S2b decision 9.

**10. Dependencies are runtime, not dev.** Auto-upgrade on open means the CLI needs them at run time. All three are embedded libraries, not cloud-only. Recorded in ADR-0003.

## Risks / Trade-offs

- [duckdb-engine is a community dialect and may lag DuckDB releases] → pin in `uv.lock`; the spike checks the current pair; migrations only use plain SQL through `op.execute`, so the surface used is small.
- [Heavy dependency tree (SQLAlchemy) for three tables] → accepted by the user's choice; confined to one module.
- [Auto-migrate on open surprises a user with an older checkout] → refusal of newer schemas (decision 7) and the backup (decision 6).
- [Alembic downgrade not exercised] → no downgrade command is exposed; revisions may define `downgrade()` but it is not tested here.
- [dbt later reads a file that holds `alembic_version`] → S8 must ignore that table; noted for the S8 design.
- [Two writers during migration] → same single-writer rule as S2b; lock failures still map to the `locked` error.

## Migration Plan

Additive for users: the first `registry sync` or `show` after this change stamps the existing file at `0001` (no data change) and adds `alembic_version`. Rollback: remove the module, dependencies and the extra table; data tables are untouched.

## Open Questions

- Should a `rag corpus registry migrate --check` exist for CI? Not needed until there is more than one revision.
- Keep how many backups? Currently unbounded; revisit if S3 produces frequent migrations.

## Spike outcome (decision 8)

Pinned: alembic 1.20.1, sqlalchemy 2.1.10, duckdb-engine 0.17.0, duckdb 2.0.1.

- Alembic ships no impl for `duckdb`; `MigrationContext.configure` raised `KeyError: 'duckdb'`. Fix: a three-line `DefaultImpl` subclass with `__dialect__ = "duckdb"` and `transactional_ddl = True` in `migrate.py`. `alembic_version` DDL then works.
- File path: an engine built with `creator=lambda: ConnectionWrapper(duckdb.connect(path))` and `NullPool` runs the migration; after `dispose()` a raw `duckdb` connection opens the file fine.
- `:memory:`: handing Alembic a bare duckdb connection fails inside SQLAlchemy (`cursor.connection` missing, psycopg2 `post_exec` path). Wrapping a cursor of the live connection (`ConnectionWrapper(conn.cursor())`) works, and disposing the engine leaves the registry's connection open.
- Inspection (recorded revision, table presence, row counts) uses plain duckdb SQL, not SQLAlchemy, so the backup copy happens while no engine holds the file.
- Failing revision: DDL is transactional, so a failed revision rolls back and the file stays at the old revision (tested).
- No fallback needed.
