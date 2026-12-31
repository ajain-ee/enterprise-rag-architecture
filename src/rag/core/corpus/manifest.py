from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Annotated, Any

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic.functional_validators import BeforeValidator

MANIFEST_COLUMNS: tuple[str, ...] = (
    "document_id",
    "title",
    "issuer",
    "filename",
    "source_page_url",
    "source_pdf_url",
    "issue_date",
    "effective_date",
    "version",
    "relation",
    "relates_to",
    "status",
    "retrieved_on",
    "terms_note",
)

_KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Issuer(StrEnum):
    RBI = "RBI"
    CERT_IN = "CERT-In"


class Status(StrEnum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    WITHDRAWN = "withdrawn"
    RESTRICTED = "restricted"


class Relation(StrEnum):
    SUPERSEDES = "supersedes"
    AMENDS = "amends"


class TermsNote(StrEnum):
    RBI_COPYRIGHT_POLICY = "RBI-COPYRIGHT-POLICY"
    CERTIN_TERMS_NO_LICENCE = "CERTIN-TERMS-NO-LICENCE"


_ID_PREFIX = {Issuer.RBI: "rbi-", Issuer.CERT_IN: "certin-"}


def _empty_to_none(value: Any) -> Any:
    return None if isinstance(value, str) and value.strip() == "" else value


OptionalStr = Annotated[str | None, BeforeValidator(_empty_to_none)]
OptionalRelation = Annotated[Relation | None, BeforeValidator(_empty_to_none)]


class ManifestRow(BaseModel):
    """One validated row of `corpus/manifest.csv`. Knows nothing about other rows."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    title: str
    issuer: Issuer
    filename: str
    source_page_url: AnyHttpUrl
    source_pdf_url: AnyHttpUrl
    issue_date: date
    effective_date: date
    version: str
    relation: OptionalRelation = None
    relates_to: OptionalStr = None
    status: Status
    retrieved_on: date
    terms_note: TermsNote

    @field_validator("document_id")
    @classmethod
    def _id_is_kebab(cls, value: str) -> str:
        if not _KEBAB.fullmatch(value):
            raise ValueError("must be lowercase kebab-case")
        return value

    @field_validator("title", "version")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty")
        return value

    @field_validator("filename")
    @classmethod
    def _filename_shape(cls, value: str) -> str:
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or path.suffix.lower() != ".pdf":
            raise ValueError("must be a relative .pdf path without '..'")
        return value

    @model_validator(mode="after")
    def _cross_field(self) -> ManifestRow:
        problems: list[str] = []
        prefix = _ID_PREFIX[self.issuer]
        if not self.document_id.startswith(prefix):
            problems.append(f"document_id: must start with '{prefix}' for issuer {self.issuer.value}")
        if self.effective_date < self.issue_date:
            problems.append("effective_date: is earlier than issue_date")
        if (self.relation is None) != (self.relates_to is None):
            field = "relates_to" if self.relates_to is None else "relation"
            problems.append(f"{field}: relation and relates_to must be set together")
        if self.relates_to is not None and self.relates_to == self.document_id:
            problems.append("relates_to: a row cannot relate to itself")
        if problems:
            raise ValueError("; ".join(problems))
        return self


@dataclass(frozen=True)
class ManifestIssue:
    """A problem found in the manifest, located by CSV file line (header is line 1).

    Line 0 means the issue is not tied to one line (unreadable file, file-presence checks).
    """

    line: int
    document_id: str
    field: str
    message: str

    def render(self, source: str) -> str:
        doc = self.document_id or "-"
        where = f"{source}:{self.line}" if self.line else source
        return f"{where}  {doc}  {self.field}: {self.message}"


def _row_issues(line: int, raw: dict[str, str], exc: ValidationError) -> list[ManifestIssue]:
    doc_id = raw.get("document_id", "") or ""
    issues: list[ManifestIssue] = []
    for err in exc.errors():
        msg = err["msg"].removeprefix("Value error, ")
        if err["loc"]:
            field = str(err["loc"][0])
            given = raw.get(field)
            detail = f"{given!r}: {msg}" if given is not None and err["type"] != "missing" else msg
            issues.append(ManifestIssue(line, doc_id, field, detail))
            continue
        for part in msg.split("; "):
            field, _, text = part.partition(": ")
            issues.append(ManifestIssue(line, doc_id, field, text))
    return issues


def _table_issues(rows: list[tuple[int, ManifestRow]], all_ids: set[str]) -> list[ManifestIssue]:
    issues: list[ManifestIssue] = []
    by_file: dict[str, int] = {}
    for line, row in rows:
        if row.filename in by_file:
            issues.append(
                ManifestIssue(line, row.document_id, "filename", f"duplicate of line {by_file[row.filename]}")
            )
        else:
            by_file[row.filename] = line

    superseded_ids = {r.relates_to for _, r in rows if r.relation is Relation.SUPERSEDES}
    for line, row in rows:
        if row.relates_to is not None and row.relates_to not in all_ids:
            issues.append(
                ManifestIssue(line, row.document_id, "relates_to", f"{row.relates_to!r} matches no document_id")
            )
        if row.status is Status.ACTIVE and row.document_id in superseded_ids:
            issues.append(
                ManifestIssue(line, row.document_id, "status", "is active but another row supersedes it")
            )
        if row.status is Status.SUPERSEDED and row.document_id not in superseded_ids:
            issues.append(
                ManifestIssue(line, row.document_id, "status", "is superseded but no row supersedes it")
            )
    return issues


def load_manifest(path: Path) -> tuple[list[ManifestRow], list[ManifestIssue]]:
    """Read and validate the manifest, collecting every issue instead of stopping at the first."""
    try:
        handle = path.open(encoding="utf-8", newline="")
    except OSError as exc:
        return [], [ManifestIssue(0, "", "file", f"cannot read {path}: {exc.strerror or exc}")]

    with handle:
        try:
            reader = csv.reader(handle)
            header = next(reader, None)
            if header is None:
                return [], [ManifestIssue(1, "", "header", "file is empty")]
            if tuple(header) != MANIFEST_COLUMNS:
                expected = ",".join(MANIFEST_COLUMNS)
                return [], [ManifestIssue(1, "", "header", f"expected columns {expected}; got {','.join(header)}")]

            issues: list[ManifestIssue] = []
            valid: list[tuple[int, ManifestRow]] = []
            seen_ids: dict[str, int] = {}
            for fields in reader:
                line = reader.line_num
                if not fields:
                    continue
                if len(fields) != len(MANIFEST_COLUMNS):
                    doc_id = fields[0] if fields else ""
                    issues.append(
                        ManifestIssue(
                            line, doc_id, "row", f"expected {len(MANIFEST_COLUMNS)} columns, got {len(fields)}"
                        )
                    )
                    continue
                raw = dict(zip(MANIFEST_COLUMNS, fields, strict=True))
                doc_id = raw["document_id"]
                if doc_id in seen_ids:
                    issues.append(ManifestIssue(line, doc_id, "document_id", f"duplicate of line {seen_ids[doc_id]}"))
                else:
                    seen_ids[doc_id] = line
                try:
                    valid.append((line, ManifestRow.model_validate(raw)))
                except ValidationError as exc:
                    issues.extend(_row_issues(line, raw, exc))
        except (csv.Error, UnicodeDecodeError) as exc:
            return [], [ManifestIssue(0, "", "file", f"cannot parse {path}: {exc}")]

    issues.extend(_table_issues(valid, set(seen_ids)))
    issues.sort(key=lambda i: (i.line, i.field))
    return [row for _, row in valid], issues


def check_files(rows: list[ManifestRow], landing_dir: Path) -> list[ManifestIssue]:
    """Opt-in check that each row's file exists and no landed PDF is unreferenced."""
    issues: list[ManifestIssue] = []
    for row in rows:
        if not (landing_dir / row.filename).is_file():
            issues.append(ManifestIssue(0, row.document_id, "filename", f"{row.filename} not found in {landing_dir}"))
    referenced = {row.filename for row in rows}
    for issuer_dir in ("rbi", "certin"):
        folder = landing_dir / issuer_dir
        if not folder.is_dir():
            continue
        for pdf in sorted(folder.glob("*.pdf")):
            rel = pdf.relative_to(landing_dir).as_posix()
            if rel not in referenced:
                issues.append(ManifestIssue(0, "", "filename", f"{rel} is not referenced by any row"))
    return issues
