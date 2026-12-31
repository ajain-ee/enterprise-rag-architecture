from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from rag.core.corpus import Registry, RegistryError

HOLDER = """
import sys, duckdb
c = duckdb.connect(sys.argv[1])
print("ready", flush=True)
sys.stdin.readline()
"""


def test_locked_file_gives_registry_error(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    Registry(path).close()
    proc = subprocess.Popen(
        [sys.executable, "-I", "-c", HOLDER, str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdout is not None and proc.stdout.readline().strip() == "ready"
        with pytest.raises(RegistryError) as info:
            Registry(path)
        assert "locked" in str(info.value)
        assert str(path) in str(info.value)
        assert info.value.__cause__ is not None
    finally:
        assert proc.stdin is not None
        proc.stdin.write("\n")
        proc.stdin.flush()
        proc.wait(timeout=10)


def test_non_duckdb_file_gives_registry_error(tmp_path: Path) -> None:
    path = tmp_path / "reg.duckdb"
    path.write_text("this is not a database" * 100)
    with pytest.raises(RegistryError) as info:
        Registry(path)
    assert info.value.__cause__ is not None
