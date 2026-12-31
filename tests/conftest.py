from __future__ import annotations

from pathlib import Path

import pytest
from manifest_helpers import RowFactory, WriteManifest, make_row, write_rows


@pytest.fixture
def row() -> RowFactory:
    return make_row


@pytest.fixture
def write_manifest(tmp_path: Path) -> WriteManifest:
    def _write(rows: list[dict[str, str]]) -> Path:
        return write_rows(tmp_path / "manifest.csv", rows)

    return _write
