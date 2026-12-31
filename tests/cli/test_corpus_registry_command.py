from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from manifest_helpers import WriteManifest, make_row
from typer.testing import CliRunner

from rag.cli import app
from rag.core.corpus import Registry, load_manifest

runner = CliRunner()
REAL = Path(__file__).resolve().parents[2] / "corpus" / "manifest.csv"


def _sync(reg: Path, manifest: Path = REAL):
    return runner.invoke(app, ["corpus", "registry", "sync", "--manifest", str(manifest), "--registry", str(reg)])


def _show(reg: Path):
    return runner.invoke(app, ["corpus", "registry", "show", "--registry", str(reg)])


def test_first_then_second_sync(tmp_path: Path) -> None:
    reg = tmp_path / "r.duckdb"
    first = _sync(reg)
    assert first.exit_code == 0 and "added 25" in first.output and reg.is_file()
    second = _sync(reg)
    assert second.exit_code == 0 and "unchanged 25" in second.output and "added 0" in second.output


def test_invalid_manifest_creates_no_file(tmp_path: Path, write_manifest: WriteManifest) -> None:
    reg = tmp_path / "r.duckdb"
    result = _sync(reg, write_manifest([make_row(status="actve")]))
    assert result.exit_code == 1
    assert "manifest.csv:2  rbi-sample-md-2025  status:" in result.output
    assert not reg.exists()


def test_removed_row_line(tmp_path: Path, write_manifest: WriteManifest) -> None:
    reg = tmp_path / "r.duckdb"
    a = make_row()
    b = make_row(document_id="rbi-other-2025", filename="rbi/OTHER.pdf", source_pdf_url="https://rbidocs.rbi.org.in/O.PDF")
    assert _sync(reg, write_manifest([a, b])).exit_code == 0
    result = _sync(reg, write_manifest([a]))
    assert result.exit_code == 0
    assert "1 document(s)" in result.output and "no longer in the manifest" in result.output


def test_show_without_versions(tmp_path: Path) -> None:
    reg = tmp_path / "r.duckdb"
    _sync(reg)
    result = _show(reg)
    lines = result.output.strip().splitlines()
    assert result.exit_code == 0 and len(lines) == 25
    assert all(line.endswith("-  -") for line in lines)


def test_show_with_version(tmp_path: Path) -> None:
    reg = tmp_path / "r.duckdb"
    _sync(reg)
    rows, _ = load_manifest(REAL)
    with Registry(reg) as r:
        r.record_version(rows[0].document_id, "ab" * 32, 5, "k")
    result = _show(reg)
    line = next(ln for ln in result.output.splitlines() if ln.startswith(rows[0].document_id))
    assert line.endswith("1  " + "ab" * 6)


def test_show_without_file_gives_hint(tmp_path: Path) -> None:
    reg = tmp_path / "r.duckdb"
    result = _show(reg)
    assert result.exit_code == 1 and "registry sync" in result.output
    assert not reg.exists()


def test_show_locked_file_one_line_error(tmp_path: Path) -> None:
    reg = tmp_path / "r.duckdb"
    _sync(reg)
    holder = "import sys,duckdb;c=duckdb.connect(sys.argv[1]);print('ready',flush=True);sys.stdin.readline()"
    proc = subprocess.Popen([sys.executable, "-I", "-c", holder, str(reg)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert proc.stdout is not None and proc.stdout.readline().strip() == "ready"
        result = _show(reg)
        assert result.exit_code == 1
        assert "locked" in result.output
        assert "Traceback" not in result.output
    finally:
        assert proc.stdin is not None
        proc.stdin.write("\n")
        proc.stdin.flush()
        proc.wait(timeout=10)
