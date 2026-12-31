## 1. Dependencies and spike

- [x] 1.1 `uv add alembic sqlalchemy duckdb-engine`; confirm `uv.lock` records the pinned versions
- [x] 1.2 Widen `.gitignore` so `data/registry.duckdb.bak-*` is ignored; confirm `git status` ignores a file created there
- [x] 1.3 Spike (design decision 8): programmatic Alembic upgrade on a file path and on `:memory:` through a shared connection, with `alembic_version` created and a raw `duckdb` connection opened afterwards. Record the outcome and any fallback in `design.md`

## 2. Migrations package

- [x] 2.1 Create `src/rag/core/corpus/migrations/` (`env.py`, `script.py.mako`, `versions/`) packaged with the code; confirm it is included in the built wheel
- [x] 2.2 Write revision `0001` with the S2b schema verbatim (tables, CHECK, FK, `fetch_event_seq`)
- [x] 2.3 Add a test that `0001` produces the same table and column set as the S2b schema listing in `design.md` of the archived S2b change

## 3. Registry open path

- [x] 3.1 Replace the `_SCHEMA` run in `Registry.__init__` with "upgrade to head" (programmatic Alembic config, engine disposed before the raw connection opens)
- [x] 3.2 Adopt S2b files: tables present and no `alembic_version` stamps `0001`; partial set of tables raises `RegistryError` without modifying the file
- [x] 3.3 Refuse an unknown recorded revision with `RegistryError` naming path and revision
- [x] 3.4 Backup: copy to `<name>.bak-<from_revision>` before applying pending revisions when any registry table has rows; none for an empty or new file
- [x] 3.5 Wrap Alembic and SQLAlchemy errors in `RegistryError` with `from err`; keep the `locked` message mapping

## 4. Tests

- [x] 4.1 `tests/core/corpus/test_registry_migrations.py`: fresh file at head; reopen at head applies nothing and makes no backup; recorded revision equals the latest packaged one
- [x] 4.2 Same file: a test-only extra revision (temporary script directory) applies to a populated file, keeps data, and leaves a backup named for the old revision
- [x] 4.3 Same file: S2b-built file (created with the old `_SCHEMA` SQL inside the test) is adopted and keeps its documents; half-built file is rejected unmodified
- [x] 4.4 Same file: unknown revision `zz99` is refused with path in the message and the file unchanged; a failing revision gives `RegistryError` with `__cause__`
- [x] 4.5 Confirm the existing registry, CLI and config tests still pass unchanged

## 5. Docs and plan

- [x] 5.1 Amend ADR-0003: Alembic decided for registry schema migrations at P1.S2c, hand-written SQL, upgrade on open, backup, runtime dependencies (not cloud-only)
- [x] 5.2 `PLAN.md`: tick P1.S2b, add P1.S2c after it, add an amendment note; update `docs/data-platform-scope.md` if it lists the story order
- [x] 5.3 Add a short "Migrations" paragraph to the Registry section of `corpus/README.md` (how to add a revision)

## 6. Verification

- [x] 6.1 Run `uv run ruff check .`, `uv run pytest` and `uv run validate-agent-context`
- [x] 6.2 Build an S2b-style file with the previous commit's code, run `uv run rag corpus registry show` on it, and record the observed output and backup behaviour
