from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
from alembic import command
from alembic.config import Config
from alembic.ddl.impl import DefaultImpl
from alembic.script import ScriptDirectory
from duckdb_engine import ConnectionWrapper
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from rag.core.corpus.errors import RegistryError

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
ADOPT_REVISION = "0001"
REGISTRY_TABLES = ("documents", "versions", "fetch_events")


class _DuckDBImpl(DefaultImpl):
    """Tells Alembic how to talk to DuckDB (it ships no impl for it)."""

    __dialect__ = "duckdb"
    transactional_ddl = True


def _present_tables(conn: duckdb.DuckDBPyConnection) -> set[str]:
    rows = conn.execute("SELECT table_name FROM information_schema.tables").fetchall()
    return {r[0] for r in rows}


def _has_rows(conn: duckdb.DuckDBPyConnection, tables: set[str]) -> bool:
    for name in REGISTRY_TABLES:
        if name in tables:
            row = conn.execute(f"SELECT count(*) FROM {name}").fetchone()
            if row and row[0]:
                return True
    return False


def _recorded_revision(conn: duckdb.DuckDBPyConnection, tables: set[str]) -> str | None:
    if "alembic_version" not in tables:
        return None
    row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
    return str(row[0]) if row else None


def _config(script_dir: Path, engine_conn: object) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(script_dir))
    cfg.attributes["connection"] = engine_conn
    return cfg


def upgrade_to_head(
    path: str,
    memory_conn: duckdb.DuckDBPyConnection | None = None,
    script_dir: Path = MIGRATIONS_DIR,
) -> None:
    """Bring the registry at `path` to the latest packaged revision.

    For a file, `path` must not be open by this process. For `:memory:`, pass the live
    `memory_conn`; it is left open. Raises RegistryError for refusals; other errors
    (DuckDB, SQLAlchemy, Alembic) propagate to the caller to be wrapped.
    """
    script = ScriptDirectory(str(script_dir))
    head = script.get_current_head()
    known = {rev.revision for rev in script.walk_revisions()}

    owned = memory_conn is None
    inspect_conn = duckdb.connect(path) if memory_conn is None else memory_conn
    try:
        tables = _present_tables(inspect_conn)
        recorded = _recorded_revision(inspect_conn, tables)
        populated = _has_rows(inspect_conn, tables)
    finally:
        if owned:
            inspect_conn.close()

    adopt = False
    if recorded is None:
        present = tables & set(REGISTRY_TABLES)
        if present and present != set(REGISTRY_TABLES):
            missing = ", ".join(sorted(set(REGISTRY_TABLES) - present))
            raise RegistryError(f"registry has no recorded revision and is missing tables ({missing}): {path}")
        adopt = bool(present)
        current: str | None = ADOPT_REVISION if adopt else None
    else:
        if recorded not in known:
            raise RegistryError(f"registry schema revision {recorded!r} is unknown to this code: {path}")
        current = recorded

    if current == head:
        if not adopt:
            return
    elif populated and current is not None and memory_conn is None:
        backup = Path(f"{path}.bak-{current}")
        shutil.copy2(path, backup)

    if memory_conn is None:
        engine = create_engine("duckdb://", creator=lambda: ConnectionWrapper(duckdb.connect(path)), poolclass=NullPool)
    else:
        engine = create_engine(
            "duckdb://", creator=lambda: ConnectionWrapper(memory_conn.cursor()), poolclass=NullPool
        )
    try:
        with engine.begin() as conn:
            cfg = _config(script_dir, conn)
            if adopt:
                command.stamp(cfg, ADOPT_REVISION)
            command.upgrade(cfg, "head")
    finally:
        engine.dispose()
