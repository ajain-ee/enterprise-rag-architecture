from __future__ import annotations

from pathlib import Path

from manifest_helpers import WriteManifest, make_row
from typer.testing import CliRunner

from rag.cli import app

runner = CliRunner()


def test_clean_manifest_exits_zero(write_manifest: WriteManifest) -> None:
    path = write_manifest([make_row()])
    result = runner.invoke(app, ["corpus", "manifest", "check", "--manifest", str(path)])
    assert result.exit_code == 0
    assert "1 rows, no issues" in result.output


def test_bad_status_names_line_row_field(write_manifest: WriteManifest) -> None:
    path = write_manifest([make_row(status="actve")])
    result = runner.invoke(app, ["corpus", "manifest", "check", "--manifest", str(path)])
    assert result.exit_code == 1
    assert "manifest.csv:2  rbi-sample-md-2025  status:" in result.output


def test_duplicate_and_dangling_reported_together(write_manifest: WriteManifest) -> None:
    rows = [
        make_row(),
        make_row(filename="rbi/B.pdf"),
        make_row(document_id="rbi-c-md-2025", filename="rbi/C.pdf", relation="amends", relates_to="rbi-nope-md-2020"),
    ]
    result = runner.invoke(app, ["corpus", "manifest", "check", "--manifest", str(write_manifest(rows))])
    assert result.exit_code == 1
    assert "document_id: duplicate of line 2" in result.output
    assert "relates_to: 'rbi-nope-md-2020' matches no document_id" in result.output


def test_missing_manifest_has_no_traceback(tmp_path: Path) -> None:
    result = runner.invoke(app, ["corpus", "manifest", "check", "--manifest", str(tmp_path / "nope.csv")])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "cannot read" in result.output
