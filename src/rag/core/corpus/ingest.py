from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath

from rag.core.corpus.registry import (
    DocumentRecord,
    FetchOutcome,
    Registry,
    RegistryError,
)
from rag.ports.object_store import ObjectStore, ObjectStoreError
from rag.ports.source_connector import Candidate, SourceConnector, SourceError


class QuarantineReason(StrEnum):
    """Stable codes for why a file was kept out of the corpus."""

    NOT_PDF = "not_pdf"
    UNREADABLE = "unreadable"
    NO_PAGES = "no_pages"


@dataclass(frozen=True)
class GateRejection:
    """A gate's verdict that a file must be quarantined instead of stored."""

    code: QuarantineReason
    message: str


Gate = Callable[[Candidate, bytes], GateRejection | None]


@dataclass(frozen=True)
class ItemResult:
    name: str
    outcome: FetchOutcome
    document_id: str | None = None
    version_no: int | None = None
    sha256: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class IngestResult:
    items: tuple[ItemResult, ...]
    documents_without_file: int

    def _count(self, outcome: FetchOutcome) -> int:
        return sum(1 for item in self.items if item.outcome is outcome)

    @property
    def stored(self) -> int:
        return self._count(FetchOutcome.STORED)

    @property
    def unchanged(self) -> int:
        return self._count(FetchOutcome.UNCHANGED)

    @property
    def unregistered(self) -> int:
        return self._count(FetchOutcome.UNREGISTERED)

    @property
    def quarantined(self) -> int:
        return self._count(FetchOutcome.QUARANTINED)

    @property
    def failed(self) -> int:
        return self._count(FetchOutcome.FAILED)

    @property
    def unregistered_names(self) -> tuple[str, ...]:
        return tuple(i.name for i in self.items if i.outcome is FetchOutcome.UNREGISTERED)

    @property
    def quarantined_items(self) -> tuple[ItemResult, ...]:
        return tuple(i for i in self.items if i.outcome is FetchOutcome.QUARANTINED)

    @property
    def failed_items(self) -> tuple[ItemResult, ...]:
        return tuple(i for i in self.items if i.outcome is FetchOutcome.FAILED)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _source_slug(document: DocumentRecord) -> str:
    return re.sub(r"[^a-z0-9]", "", document.issuer.lower())


def quarantine_key(document: DocumentRecord, sha256: str) -> str:
    return f"quarantine/{_source_slug(document)}/{document.document_id}/{sha256}.bin"


def object_key(document: DocumentRecord, version_no: int) -> str:
    source = _source_slug(document)
    ext = PurePosixPath(document.filename).suffix.lower().lstrip(".")
    return f"raw/{source}/{document.document_id}/v{version_no}.{ext}"


def ingest(
    registry: Registry,
    store: ObjectStore,
    connector: SourceConnector,
    gates: Sequence[Gate] = (),
) -> IngestResult:
    """Store changed files as the next version of their document and log every outcome.

    Bytes are written before the registry row, so a crash leaves at worst an
    unrecorded object, which the next run adopts if its hash matches.
    """
    documents = {d.filename: d for d in registry.list_documents()}
    candidates = connector.discover()
    items: list[ItemResult] = []
    matched: set[str] = set()
    for candidate in candidates:
        document = documents.get(candidate.name)
        if document is not None:
            matched.add(document.document_id)
        item = _process(registry, store, connector, gates, candidate, document)
        registry.record_fetch_event(
            candidate.locator,
            item.outcome,
            document_id=item.document_id,
            version_no=item.version_no,
            sha256=item.sha256,
            detail=item.detail,
        )
        items.append(item)
    return IngestResult(tuple(items), len(documents) - len(matched))


def _process(
    registry: Registry,
    store: ObjectStore,
    connector: SourceConnector,
    gates: Sequence[Gate],
    candidate: Candidate,
    document: DocumentRecord | None,
) -> ItemResult:
    name = candidate.name
    if document is None:
        return ItemResult(name, FetchOutcome.UNREGISTERED)
    doc_id = document.document_id
    try:
        data = connector.fetch(candidate).data
    except SourceError as err:
        return ItemResult(name, FetchOutcome.FAILED, doc_id, detail=str(err))
    digest = sha256_hex(data)
    for gate in gates:
        rejection = gate(candidate, data)
        if rejection is not None:
            return _quarantine(store, document, name, data, digest, rejection)
    try:
        latest = registry.latest_version(doc_id)
        if latest is not None and latest.sha256 == digest:
            return ItemResult(name, FetchOutcome.UNCHANGED, doc_id, latest.version_no, digest)
        next_no = 1 if latest is None else latest.version_no + 1
        key = object_key(document, next_no)
        note: str | None = None
        if not store.put_if_absent(key, data):
            if sha256_hex(store.get(key)) != digest:
                return ItemResult(
                    name,
                    FetchOutcome.FAILED,
                    doc_id,
                    sha256=digest,
                    detail=(
                        f"object {key} already exists with different content and has no registry "
                        "row; if it is a leftover from an interrupted run, delete it and re-run"
                    ),
                )
            note = f"adopted existing object {key}"
        recorded = registry.record_version(doc_id, digest, len(data), key)
        if recorded.version_no != next_no:
            return ItemResult(
                name,
                FetchOutcome.FAILED,
                doc_id,
                recorded.version_no,
                digest,
                f"key {key} is version {next_no} but the registry recorded version {recorded.version_no}",
            )
        return ItemResult(name, FetchOutcome.STORED, doc_id, recorded.version_no, digest, note)
    except (ObjectStoreError, RegistryError) as err:
        return ItemResult(name, FetchOutcome.FAILED, doc_id, sha256=digest, detail=str(err))


def _quarantine(
    store: ObjectStore,
    document: DocumentRecord,
    name: str,
    data: bytes,
    digest: str,
    rejection: GateRejection,
) -> ItemResult:
    """Keep rejected bytes under a content-addressed key; never create a version.

    The key holds our own hash, so an existing object means the same bytes were
    quarantined before and is left alone.
    """
    try:
        store.put_if_absent(quarantine_key(document, digest), data)
    except ObjectStoreError as err:
        return ItemResult(name, FetchOutcome.FAILED, document.document_id, sha256=digest, detail=str(err))
    return ItemResult(
        name,
        FetchOutcome.QUARANTINED,
        document.document_id,
        sha256=digest,
        detail=f"{rejection.code}: {rejection.message}",
    )
