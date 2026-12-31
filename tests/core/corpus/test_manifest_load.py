from __future__ import annotations

from pathlib import Path

from manifest_helpers import WriteManifest, make_row

from rag.core.corpus import MANIFEST_COLUMNS, TermsNote, load_manifest

REPO = Path(__file__).resolve().parents[3]


def _issues(rows: list[dict[str, str]], write: WriteManifest) -> list[tuple[int, str, str]]:
    _, issues = load_manifest(write(rows))
    return [(i.line, i.document_id, i.field) for i in issues]


def test_clean_file_has_no_issues(write_manifest: WriteManifest) -> None:
    rows, issues = load_manifest(write_manifest([make_row()]))
    assert len(rows) == 1 and issues == []


def test_wrong_header_stops_row_checks(tmp_path: Path) -> None:
    path = tmp_path / "m.csv"
    cols = list(MANIFEST_COLUMNS)
    cols[0], cols[1] = cols[1], cols[0]
    path.write_text(",".join(cols) + "\n" + "x,y\n", encoding="utf-8")
    rows, issues = load_manifest(path)
    assert rows == [] and [(i.line, i.field) for i in issues] == [(1, "header")]


def test_missing_file_is_an_issue(tmp_path: Path) -> None:
    rows, issues = load_manifest(tmp_path / "nope.csv")
    assert rows == [] and issues[0].field == "file"


def test_unknown_status_names_line_row_and_field(write_manifest: WriteManifest) -> None:
    got = _issues([make_row(), make_row(document_id="rbi-b-md-2025", filename="rbi/B.pdf", status="actve")], write_manifest)
    assert got == [(3, "rbi-b-md-2025", "status")]


def test_duplicate_document_id_points_to_first_line(write_manifest: WriteManifest) -> None:
    _, issues = load_manifest(write_manifest([make_row(), make_row(filename="rbi/B.pdf")]))
    assert [(i.line, i.field, i.message) for i in issues] == [(3, "document_id", "duplicate of line 2")]


def test_duplicate_id_is_found_even_when_a_row_is_invalid(write_manifest: WriteManifest) -> None:
    _, issues = load_manifest(write_manifest([make_row(status="bad"), make_row(status="bad", filename="rbi/B.pdf")]))
    assert ("document_id", "duplicate of line 2") in [(i.field, i.message) for i in issues]


def test_duplicate_filename(write_manifest: WriteManifest) -> None:
    got = _issues([make_row(), make_row(document_id="rbi-b-md-2025")], write_manifest)
    assert got == [(3, "rbi-b-md-2025", "filename")]


def test_dangling_relates_to(write_manifest: WriteManifest) -> None:
    got = _issues([make_row(relation="amends", relates_to="rbi-foo-md-2020")], write_manifest)
    assert got == [(2, "rbi-sample-md-2025", "relates_to")]


def test_supersedes_target_must_not_be_active(write_manifest: WriteManifest) -> None:
    old = make_row(document_id="rbi-old-md-2020", filename="rbi/OLD.pdf", issue_date="2020-01-01", effective_date="2020-01-01")
    new = make_row(relation="supersedes", relates_to="rbi-old-md-2020")
    assert _issues([old, new], write_manifest) == [(2, "rbi-old-md-2020", "status")]


def test_amends_target_may_be_active(write_manifest: WriteManifest) -> None:
    base = make_row(document_id="rbi-base-md-2020", filename="rbi/BASE.pdf")
    amend = make_row(relation="amends", relates_to="rbi-base-md-2020")
    assert _issues([base, amend], write_manifest) == []


def test_superseded_needs_a_superseder(write_manifest: WriteManifest) -> None:
    assert _issues([make_row(status="superseded")], write_manifest) == [(2, "rbi-sample-md-2025", "status")]


def test_withdrawn_supersedes_target_is_fine(write_manifest: WriteManifest) -> None:
    old = make_row(document_id="rbi-old-md-2020", filename="rbi/OLD.pdf", status="withdrawn")
    new = make_row(relation="supersedes", relates_to="rbi-old-md-2020")
    assert _issues([old, new], write_manifest) == []


def test_all_issues_reported_in_one_run(write_manifest: WriteManifest) -> None:
    rows = [
        make_row(status="actve"),
        make_row(filename="rbi/B.pdf"),
        make_row(document_id="rbi-c-md-2025", filename="rbi/C.pdf", relation="amends", relates_to="rbi-nope-md-2020"),
    ]
    fields = sorted(f for _, _, f in _issues(rows, write_manifest))
    assert fields == ["document_id", "relates_to", "status"]


def test_wrong_column_count_is_an_issue(tmp_path: Path) -> None:
    path = tmp_path / "m.csv"
    path.write_text(",".join(MANIFEST_COLUMNS) + "\nrbi-a-md-2025,only,three\n", encoding="utf-8")
    _, issues = load_manifest(path)
    assert [(i.line, i.document_id, i.field) for i in issues] == [(2, "rbi-a-md-2025", "row")]


def test_committed_manifest_is_clean() -> None:
    rows, issues = load_manifest(REPO / "corpus" / "manifest.csv")
    assert issues == []
    assert len(rows) == 25


def test_every_terms_note_is_defined_in_readme() -> None:
    readme = (REPO / "corpus" / "README.md").read_text(encoding="utf-8")
    assert all(note.value in readme for note in TermsNote)
