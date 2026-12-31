from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import duckdb

from rag.core.corpus.manifest import ManifestRow

_SHA256 = re.compile(r"[0-9a-f]{64}")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    document_id VARCHAR PRIMARY KEY,
    title VARCHAR NOT NULL,
    issuer VARCHAR NOT NULL,
    filename VARCHAR NOT NULL,
    source_page_url VARCHAR NOT NULL,
    source_pdf_url VARCHAR NOT NULL,
    issue_date DATE NOT NULL,
    effective_date DATE NOT NULL,
    manifest_version VARCHAR NOT NULL,
    relation VARCHAR,
    relates_to VARCHAR,
    manifest_status VARCHAR NOT NULL,
    retrieved_on DATE NOT NULL,
    terms_note VARCHAR NOT NULL,
    synced_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS versions (
    document_id VARCHAR NOT NULL REFERENCES documents (document_id),
    version_no INTEGER NOT NULL,
    sha256 VARCHAR NOT NULL CHECK (length(sha256) = 64),
    size_bytes BIGINT NOT NULL,
    object_key VARCHAR NOT NULL,
    created_at TIMESTAMP NOT NULL,
    PRIMARY KEY (document_id, version_no)
);
CREATE SEQUENCE IF NOT EXISTS fetch_event_seq;
CREATE TABLE IF NOT EXISTS fetch_events (
    event_id BIGINT PRIMARY KEY DEFAULT nextval('fetch_event_seq'),
    document_id VARCHAR,
    locator VARCHAR NOT NULL,
    outcome VARCHAR NOT NULL,
    version_no INTEGER,
    sha256 VARCHAR,
    detail VARCHAR,
    occurred_at TIMESTAMP NOT NULL
);
"""

_DOC_COLUMNS = (
    "document_id",
    "title",
    "issuer",
    "filename",
    "source_page_url",
    "source_pdf_url",
    "issue_date",
    "effective_date",
    "manifest_version",
    "relation",
    "relates_to",
    "manifest_status",
    "retrieved_on",
    "terms_note",
)
_INTENT_COLUMNS = _DOC_COLUMNS[1:]


class RegistryError(Exception):
    """Any registry failure. The original DuckDB error, if any, is `__cause__`."""


class UnknownDocument(RegistryError):
    """The document_id has not been synced into the registry."""


class FetchOutcome(StrEnum):
    STORED = "stored"
    UNCHANGED = "unchanged"
    UNREGISTERED = "unregistered"
    FAILED = "failed"


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    title: str
    issuer: str
    filename: str
    source_page_url: str
    source_pdf_url: str
    issue_date: date
    effective_date: date
    manifest_version: str
    relation: str | None
    relates_to: str | None
    manifest_status: str
    retrieved_on: date
    terms_note: str
    synced_at: datetime


@dataclass(frozen=True)
class VersionRecord:
    document_id: str
    version_no: int
    sha256: str
    size_bytes: int
    object_key: str
    created_at: datetime


@dataclass(frozen=True)
class FetchEvent:
    event_id: int
    document_id: str | None
    locator: str
    outcome: FetchOutcome
    version_no: int | None
    sha256: str | None
    detail: str | None
    occurred_at: datetime


@dataclass(frozen=True)
class SyncReport:
    added: int
    updated: int
    unchanged: int
    not_in_manifest: tuple[str, ...]


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC)


def _check_sha256(value: str) -> None:
    if not _SHA256.fullmatch(value):
        raise ValueError("sha256 must be 64 lowercase hex characters")


def _row_values(row: ManifestRow) -> tuple[Any, ...]:
    return (
        row.document_id,
        row.title,
        row.issuer.value,
        row.filename,
        str(row.source_page_url),
        str(row.source_pdf_url),
        row.issue_date,
        row.effective_date,
        row.version,
        row.relation.value if row.relation else None,
        row.relates_to,
        row.status.value,
        row.retrieved_on,
        row.terms_note.value,
    )


def _wrap(err: duckdb.Error, path: str) -> RegistryError:
    text = str(err)
    if "lock" in text.lower():
        wrapped = RegistryError(f"registry is locked by another process: {path}")
    else:
        wrapped = RegistryError(f"registry error ({path}): {text}")
    return wrapped


class Registry:
    """DuckDB-backed record of documents (intent), versions (state) and fetch events."""

    def __init__(self, path: Path | str, clock: Callable[[], datetime] = _utc_now) -> None:
        self._path = str(path)
        self._clock = clock
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        try:
            self._conn = duckdb.connect(self._path)
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        try:
            self._conn.execute(_SCHEMA)
        except duckdb.Error as err:
            self._conn.close()
            raise _wrap(err, self._path) from err

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def _now(self) -> datetime:
        return _naive_utc(self._clock())

    def sync_manifest(self, rows: Iterable[ManifestRow]) -> SyncReport:
        added = updated = unchanged = 0
        seen: set[str] = set()
        cols = ", ".join(_DOC_COLUMNS)
        marks = ", ".join("?" for _ in _DOC_COLUMNS)
        sets = ", ".join(f"{c} = ?" for c in _INTENT_COLUMNS)
        try:
            self._conn.execute("BEGIN")
            try:
                existing = {
                    r[0]: tuple(r[1:])
                    for r in self._conn.execute(f"SELECT {cols} FROM documents").fetchall()
                }
                now = self._now()
                for row in rows:
                    values = _row_values(row)
                    seen.add(row.document_id)
                    current = existing.get(row.document_id)
                    if current is None:
                        self._conn.execute(
                            f"INSERT INTO documents ({cols}, synced_at) VALUES ({marks}, ?)", [*values, now]
                        )
                        added += 1
                    elif current != values[1:]:
                        self._conn.execute(
                            f"UPDATE documents SET {sets}, synced_at = ? WHERE document_id = ?",
                            [*values[1:], now, row.document_id],
                        )
                        updated += 1
                    else:
                        unchanged += 1
                self._conn.execute("COMMIT")
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            missing = sorted(set(existing) - seen)
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        return SyncReport(added, updated, unchanged, tuple(missing))

    def list_documents(self) -> list[DocumentRecord]:
        try:
            rows = self._conn.execute(
                f"SELECT {', '.join(_DOC_COLUMNS)}, synced_at FROM documents ORDER BY document_id"
            ).fetchall()
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        return [DocumentRecord(*r[:-1], _aware(r[-1])) for r in rows]

    def record_version(self, document_id: str, sha256: str, size_bytes: int, object_key: str) -> VersionRecord:
        _check_sha256(sha256)
        created_at = self._now()
        try:
            self._conn.execute("BEGIN")
            try:
                found = self._conn.execute(
                    "SELECT 1 FROM documents WHERE document_id = ?", [document_id]
                ).fetchone()
                if found is None:
                    raise UnknownDocument(f"unknown document_id: {document_id}")
                (top,) = self._conn.execute(
                    "SELECT coalesce(max(version_no), 0) FROM versions WHERE document_id = ?", [document_id]
                ).fetchone() or (0,)
                version_no = int(top) + 1
                self._conn.execute(
                    "INSERT INTO versions VALUES (?, ?, ?, ?, ?, ?)",
                    [document_id, version_no, sha256, size_bytes, object_key, created_at],
                )
                self._conn.execute("COMMIT")
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        return VersionRecord(document_id, version_no, sha256, size_bytes, object_key, _aware(created_at))

    def versions(self, document_id: str) -> list[VersionRecord]:
        try:
            rows = self._conn.execute(
                "SELECT document_id, version_no, sha256, size_bytes, object_key, created_at "
                "FROM versions WHERE document_id = ? ORDER BY version_no",
                [document_id],
            ).fetchall()
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        return [VersionRecord(*r[:-1], _aware(r[-1])) for r in rows]

    def latest_version(self, document_id: str) -> VersionRecord | None:
        found = self.versions(document_id)
        return found[-1] if found else None

    def record_fetch_event(
        self,
        locator: str,
        outcome: FetchOutcome,
        *,
        document_id: str | None = None,
        version_no: int | None = None,
        sha256: str | None = None,
        detail: str | None = None,
    ) -> FetchEvent:
        if sha256 is not None:
            _check_sha256(sha256)
        occurred_at = self._now()
        try:
            row = self._conn.execute(
                "INSERT INTO fetch_events (document_id, locator, outcome, version_no, sha256, detail, occurred_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING event_id",
                [document_id, locator, FetchOutcome(outcome).value, version_no, sha256, detail, occurred_at],
            ).fetchone()
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        assert row is not None
        return FetchEvent(
            int(row[0]), document_id, locator, FetchOutcome(outcome), version_no, sha256, detail, _aware(occurred_at)
        )

    def fetch_events(self) -> list[FetchEvent]:
        try:
            rows = self._conn.execute(
                "SELECT event_id, document_id, locator, outcome, version_no, sha256, detail, occurred_at "
                "FROM fetch_events ORDER BY event_id"
            ).fetchall()
        except duckdb.Error as err:
            raise _wrap(err, self._path) from err
        return [FetchEvent(r[0], r[1], r[2], FetchOutcome(r[3]), r[4], r[5], r[6], _aware(r[7])) for r in rows]
