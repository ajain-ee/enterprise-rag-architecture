from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from registry_helpers import FIXED, real_rows

from rag.adapters.dropfolder import DropFolderConnector
from rag.adapters.s3 import S3ObjectStore
from rag.core.corpus import FetchOutcome, Registry, ingest

A = real_rows()[0]


@pytest.fixture
def store(moto_endpoint: str, s3_bucket: str) -> S3ObjectStore:
    return S3ObjectStore(bucket=s3_bucket, endpoint_url=moto_endpoint, region="us-east-1")


@pytest.fixture
def reg():
    with Registry(":memory:", clock=lambda: FIXED) as r:
        r.sync_manifest(real_rows())
        yield r


def _land(root: Path, data: bytes) -> None:
    path = root / A.filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def test_store_unchanged_and_edit_flow_on_s3(reg, store, tmp_path: Path) -> None:
    landing = tmp_path / "landing"
    connector = DropFolderConnector(landing)
    key = f"raw/rbi/{A.document_id}/v"

    _land(landing, b"one")
    assert ingest(reg, store, connector).stored == 1
    assert ingest(reg, store, connector).unchanged == 1
    assert store.list("raw/") == [f"{key}1.pdf"]

    _land(landing, b"two")
    assert ingest(reg, store, connector).stored == 1
    assert store.get(f"{key}1.pdf") == b"one"
    assert store.get(f"{key}2.pdf") == b"two"
    assert reg.latest_version(A.document_id).sha256 == hashlib.sha256(b"two").hexdigest()


def test_conflicting_object_is_failed_not_overwritten_on_s3(reg, store, tmp_path: Path) -> None:
    landing = tmp_path / "landing"
    key = f"raw/rbi/{A.document_id}/v1.pdf"
    store.put(key, b"someone else")
    _land(landing, b"mine")

    result = ingest(reg, store, DropFolderConnector(landing))

    assert result.failed == 1
    assert store.get(key) == b"someone else"
    assert reg.versions(A.document_id) == []
    assert reg.fetch_events()[0].outcome is FetchOutcome.FAILED


def test_orphan_with_matching_bytes_is_adopted_on_s3(reg, store, tmp_path: Path) -> None:
    landing = tmp_path / "landing"
    key = f"raw/rbi/{A.document_id}/v1.pdf"
    store.put(key, b"same")
    _land(landing, b"same")

    result = ingest(reg, store, DropFolderConnector(landing))

    assert result.stored == 1
    assert "adopted" in (result.items[0].detail or "")
    assert reg.latest_version(A.document_id).object_key == key


def test_quarantine_and_repeat_on_s3(reg, store, tmp_path: Path) -> None:
    from rag.adapters.pypdfium2 import Pypdfium2PdfParser
    from rag.core.corpus.gates import pdf_gates

    landing = tmp_path / "landing"
    connector = DropFolderConnector(landing)
    gates = pdf_gates(Pypdfium2PdfParser())
    bad = b"<html>denied</html>"
    _land(landing, bad)

    first = ingest(reg, store, connector, gates=gates)
    second = ingest(reg, store, connector, gates=gates)

    key = f"quarantine/rbi/{A.document_id}/{hashlib.sha256(bad).hexdigest()}.bin"
    assert (first.quarantined, second.quarantined) == (1, 1)
    assert store.list("") == [key]
    assert store.get(key) == bad
    assert reg.versions(A.document_id) == []
    assert [e.outcome for e in reg.fetch_events()] == [FetchOutcome.QUARANTINED] * 2
