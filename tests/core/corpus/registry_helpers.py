from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from rag.core.corpus import ManifestRow, load_manifest

REPO_MANIFEST = Path(__file__).resolve().parents[3] / "corpus" / "manifest.csv"
FIXED = datetime(2026, 1, 1, tzinfo=UTC)
HASH_A = "a" * 64
HASH_B = "b" * 64


def real_rows() -> list[ManifestRow]:
    rows, issues = load_manifest(REPO_MANIFEST)
    assert not issues
    return rows
