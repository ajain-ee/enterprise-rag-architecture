from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import pytest
from registry_helpers import real_rows

from rag.core.corpus import Registry, RegistryError
from rag.core.corpus.migrate import MIGRATIONS_DIR

S2B_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    document_id VARCHAR PRIMARY KEY, title VARCHAR NOT NULL, issuer VARCHAR NOT NULL,
    filename VARCHAR NOT NULL, source_page_url VARCHAR NOT NULL, source_pdf_url VARCHAR NOT NULL,
    issue_date DATE NOT NULL, effective_date DATE NOT NULL, manifest_version VARCHAR NOT NULL,
    relation VARCHAR, relates_to VARCHAR, manifest_status VARCHAR NOT NULL,
    retrieved_on DATE NOT NULL, terms_note VARCHAR NOT NULL, synced_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS versions (
    document_id VARCHAR NOT NULL REFERENCES documents (document_id),
    version_no INTEGER NOT NULL,
    sha256 VARCHAR NOT NULL CHECK (length(sha256) = 64),
    size_bytes BIGINT NOT NULL, object_key VARCHAR NOT NULL, created_at TIMESTAMP NOT NULL,
    PRIMARY KEY (document_id, version_no)
);
CREATE SEQUENCE IF NOT EXISTS fetch_event_seq;
CREATE TABLE IF NOT EXISTS fetch_events (
    event_id BIGINT PRIMARY KEY DEFAULT nextval('fetch_event_seq'),
    document_id VARCHAR, locator VARCHAR NOT NULL, outcome VARCHAR NOT NULL,
    version_no INTEGER, sha256 VARCHAR, detail VARCHAR, occurred_at TIMESTAMP NOT NULL
);
"""

S2B_COLUMNS = {
    "documents": [
        "document_id", "title", "issuer", "filename", "source_page_url", "source_pdf_url",
        "issue_date", "effective_date", "manifest_version", "relation", "relates_to",
        "manifest_status", "retrieved_on", "terms_note", "synced_at",
    ],
    "versions": ["document_id", "version_no", "sha256", "size_bytes", "object_key", "created_at"],
    "fetch_events": [
        "event_id", "document_id", "locator", "outcome", "version_no", "sha256", "detail", "occurred_at",
    ],
}  # fmt: skip

LATEST = max(p.stem.split("_")[0] for p in (MIGRATIONS_DIR / "versions").glob("[0-9]*.py"))

EXTRA_REVISION = '''
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE fetch_events ADD COLUMN note VARCHAR")


def downgrade() -> None:
    pass
'''

FAILING_REVISION = EXTRA_REVISION.replace(
    'op.execute("ALTER TABLE fetch_events ADD COLUMN note VARCHAR")', 'op.execute("SELECT * FROM no_such_table")'
)


def _revision(path: Path) -> str | None:
    conn = duckdb.connect(str(path), read_only=True)
    try:
        row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
    finally:
        conn.close()
    return row[0] if row else None


def _tables(path: Path) -> set[str]:
    conn = duckdb.connect(str(path), read_only=True)
    try:
        return {r[0] for r in conn.execute("SHOW TABLES").fetchall()}
    finally:
        conn.close()


def _script_dir(tmp_path: Path, extra: str) -> Path:
    target = tmp_path / "scripts"
    shutil.copytree(MIGRATIONS_DIR, target, ignore=shutil.ignore_patterns("__pycache__"))
    (target / "versions" / "0002_extra.py").write_text(extra)
    return target


def _backups(path: Path) -> list[Path]:
    return sorted(path.parent.glob(f"{path.name}.bak-*"))


def test_0001_matches_s2b_schema(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    conn = duckdb.connect(str(path), read_only=True)
    try:
        for table, columns in S2B_COLUMNS.items():
            found = [r[0] for r in conn.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{table}' ORDER BY ordinal_position").fetchall()]
            assert found == columns
    finally:
        conn.close()


def test_fresh_file_is_at_head_without_backup(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    assert _revision(path) == LATEST
    assert _backups(path) == []


def test_reopen_at_head_applies_nothing(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    with Registry(path) as reg:
        reg.sync_manifest(real_rows()[:2])
    with Registry(path) as reg:
        assert len(reg.list_documents()) == 2
    assert _revision(path) == LATEST
    assert _backups(path) == []


def test_memory_registry_is_at_head() -> None:
    with Registry(":memory:") as reg:
        assert reg.list_documents() == []


def test_pending_revision_keeps_data_and_backs_up(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    with Registry(path) as reg:
        reg.sync_manifest(real_rows()[:3])
    scripts = _script_dir(tmp_path, EXTRA_REVISION)
    with Registry(path, migrations_dir=scripts) as reg:
        assert len(reg.list_documents()) == 3
    assert _revision(path) == "0002"
    backups = _backups(path)
    assert [b.name for b in backups] == ["reg.duckdb.bak-0001"]
    assert _revision(backups[0]) == "0001"
    conn = duckdb.connect(str(backups[0]), read_only=True)
    try:
        assert conn.execute("SELECT count(*) FROM documents").fetchone() == (3,)
    finally:
        conn.close()


def test_pending_revision_on_empty_file_makes_no_backup(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    Registry(path, migrations_dir=_script_dir(tmp_path, EXTRA_REVISION)).close()
    assert _revision(path) == "0002"
    assert _backups(path) == []


def test_s2b_file_is_adopted(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    conn = duckdb.connect(str(path))
    conn.execute(S2B_SCHEMA)
    conn.execute(
        "INSERT INTO documents VALUES ('d1','t','RBI','f.pdf','http://a','http://b',"
        "'2024-01-01','2024-01-01','1',NULL,NULL,'active','2024-01-02','n','2024-01-03 00:00:00')"
    )
    conn.close()
    with Registry(path) as reg:
        assert [d.document_id for d in reg.list_documents()] == ["d1"]
    assert _revision(path) == LATEST
    assert _backups(path) == []


def test_half_built_file_is_rejected_unmodified(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    conn = duckdb.connect(str(path))
    conn.execute("CREATE TABLE documents (document_id VARCHAR PRIMARY KEY)")
    conn.close()
    with pytest.raises(RegistryError) as info:
        Registry(path)
    assert str(path) in str(info.value)
    assert _tables(path) == {"documents"}


def test_unknown_revision_is_refused_unchanged(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    conn = duckdb.connect(str(path))
    conn.execute("UPDATE alembic_version SET version_num = 'zz99'")
    conn.close()
    with pytest.raises(RegistryError) as info:
        Registry(path)
    assert str(path) in str(info.value)
    assert "zz99" in str(info.value)
    assert _revision(path) == "zz99"
    assert _backups(path) == []


def test_failing_revision_raises_registry_error_with_cause(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    with pytest.raises(RegistryError) as info:
        Registry(path, migrations_dir=_script_dir(tmp_path, FAILING_REVISION))
    assert info.value.__cause__ is not None
    assert _revision(path) == LATEST
    Registry(path).close()
