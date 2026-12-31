from __future__ import annotations

import pytest
from registry_helpers import FIXED, HASH_A, HASH_B, real_rows

from rag.core.corpus import Registry, UnknownDocument


@pytest.fixture
def reg():
    with Registry(":memory:", clock=lambda: FIXED) as r:
        r.sync_manifest(real_rows())
        yield r


def test_numbering_and_repeated_hash(reg: Registry) -> None:
    doc = real_rows()[0].document_id
    assert reg.record_version(doc, HASH_A, 1, "k1").version_no == 1
    assert reg.record_version(doc, HASH_B, 2, "k2").version_no == 2
    assert reg.record_version(doc, HASH_A, 1, "k3").version_no == 3


def test_numbering_is_per_document(reg: Registry) -> None:
    a, b = real_rows()[:2]
    assert reg.record_version(a.document_id, HASH_A, 1, "k").version_no == 1
    assert reg.record_version(b.document_id, HASH_A, 1, "k").version_no == 1


def test_unknown_document_writes_nothing(reg: Registry) -> None:
    with pytest.raises(UnknownDocument):
        reg.record_version("nope", HASH_A, 1, "k")
    assert reg.versions("nope") == []


@pytest.mark.parametrize("bad", ["abc123", "A" * 64, "g" * 64, ""])
def test_bad_hash_rejected(reg: Registry, bad: str) -> None:
    doc = real_rows()[0].document_id
    with pytest.raises(ValueError):
        reg.record_version(doc, bad, 1, "k")
    assert reg.versions(doc) == []


def test_latest_version(reg: Registry) -> None:
    doc = real_rows()[0].document_id
    assert reg.latest_version(doc) is None
    assert reg.latest_version("nope") is None
    first = reg.record_version(doc, HASH_A, 1, "k1")
    assert reg.latest_version(doc) == first
    second = reg.record_version(doc, HASH_B, 2, "k2")
    assert reg.latest_version(doc) == second
    assert second.created_at == FIXED
