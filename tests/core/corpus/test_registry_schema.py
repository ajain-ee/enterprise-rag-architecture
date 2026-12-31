from __future__ import annotations

from pathlib import Path

import duckdb
from registry_helpers import real_rows

from rag.core.corpus import Registry


def test_first_open_creates_dir_file_and_tables(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "reg.duckdb"
    with Registry(path) as reg:
        assert reg.list_documents() == []
    assert path.is_file()
    conn = duckdb.connect(str(path), read_only=True)
    tables = {r[0] for r in conn.execute("SHOW TABLES").fetchall()}
    conn.close()
    assert {"documents", "versions", "fetch_events"} <= tables


def test_reopen_keeps_data(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    with Registry(path) as reg:
        reg.sync_manifest(real_rows()[:2])
    with Registry(path) as reg:
        assert len(reg.list_documents()) == 2


def test_context_manager_releases_file(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    with Registry(path):
        pass
    with Registry(path):
        pass


def test_memory_path_works() -> None:
    with Registry(":memory:") as reg:
        assert reg.list_documents() == []
