from __future__ import annotations

from pathlib import Path

from manifest_helpers import make_row

from rag.core.corpus import ManifestRow, check_files


def _row(name: str, doc: str) -> ManifestRow:
    return ManifestRow.model_validate(make_row(document_id=doc, filename=name))


def test_present_file_passes(tmp_path: Path) -> None:
    (tmp_path / "rbi").mkdir()
    (tmp_path / "rbi" / "A.pdf").write_bytes(b"%PDF")
    assert check_files([_row("rbi/A.pdf", "rbi-a-md-2025")], tmp_path) == []


def test_missing_file_names_row_and_field(tmp_path: Path) -> None:
    issues = check_files([_row("rbi/A.pdf", "rbi-a-md-2025")], tmp_path)
    assert [(i.document_id, i.field) for i in issues] == [("rbi-a-md-2025", "filename")]


def test_unreferenced_pdf_is_reported(tmp_path: Path) -> None:
    (tmp_path / "certin").mkdir()
    (tmp_path / "certin" / "extra.pdf").write_bytes(b"%PDF")
    issues = check_files([], tmp_path)
    assert len(issues) == 1 and "certin/extra.pdf" in issues[0].message
