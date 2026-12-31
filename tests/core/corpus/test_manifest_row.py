from __future__ import annotations

from datetime import date

import pytest
from manifest_helpers import make_row
from pydantic import ValidationError

from rag.core.corpus import ManifestRow, Relation, Status


def _fields(exc: ValidationError) -> str:
    return " | ".join(f"{e['loc']}{e['msg']}" for e in exc.errors())


def test_valid_row_is_typed() -> None:
    parsed = ManifestRow.model_validate(make_row(relation="supersedes", relates_to="rbi-old-md-2020"))
    assert parsed.issue_date == date(2025, 1, 10)
    assert parsed.status is Status.ACTIVE
    assert parsed.relation is Relation.SUPERSEDES


def test_empty_relation_cells_are_absent() -> None:
    parsed = ManifestRow.model_validate(make_row())
    assert parsed.relation is None and parsed.relates_to is None


def test_unknown_status_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(status="actve"))
    assert "status" in _fields(exc.value)


@pytest.mark.parametrize("field", ["status", "effective_date"])
def test_tbc_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(**{field: "TBC"}))
    assert field in _fields(exc.value)


def test_prefix_must_match_issuer() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(issuer="CERT-In", terms_note="CERTIN-TERMS-NO-LICENCE"))
    assert "document_id: must start with 'certin-'" in str(exc.value)


def test_document_id_must_be_kebab_case() -> None:
    with pytest.raises(ValidationError):
        ManifestRow.model_validate(make_row(document_id="rbi_Sample"))


def test_effective_date_before_issue_date_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(issue_date="2025-05-08", effective_date="2022-09-02"))
    assert "effective_date" in str(exc.value)


def test_relation_without_target_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(relation="supersedes"))
    assert "relates_to" in str(exc.value)


def test_target_without_relation_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(relates_to="rbi-old-md-2020"))
    assert "relation" in str(exc.value)


def test_self_relation_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(relation="amends", relates_to="rbi-sample-md-2025"))
    assert "itself" in str(exc.value)


def test_non_http_url_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(source_pdf_url="ftp://example.org/a.pdf"))
    assert "source_pdf_url" in _fields(exc.value)


@pytest.mark.parametrize("name", ["/abs/a.pdf", "rbi/../a.pdf", "rbi/a.txt"])
def test_bad_filename_is_rejected(name: str) -> None:
    with pytest.raises(ValidationError) as exc:
        ManifestRow.model_validate(make_row(filename=name))
    assert "filename" in _fields(exc.value)
