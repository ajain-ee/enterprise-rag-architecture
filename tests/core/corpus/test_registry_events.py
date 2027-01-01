from __future__ import annotations

import pytest
from registry_helpers import HASH_A

from rag.core.corpus import FetchOutcome, Registry


def test_unregistered_event_has_no_document() -> None:
    with Registry(":memory:") as reg:
        reg.record_fetch_event("landing/x.pdf", FetchOutcome.UNREGISTERED)
        (event,) = reg.fetch_events()
        assert event.document_id is None
        assert event.outcome is FetchOutcome.UNREGISTERED


def test_stored_event_keeps_version_and_hash() -> None:
    with Registry(":memory:") as reg:
        reg.record_fetch_event("l", FetchOutcome.STORED, document_id="d", version_no=1, sha256=HASH_A)
        (event,) = reg.fetch_events()
        assert (event.version_no, event.sha256, event.document_id) == (1, HASH_A, "d")


def test_bad_hash_rejected() -> None:
    with Registry(":memory:") as reg:
        with pytest.raises(ValueError):
            reg.record_fetch_event("l", FetchOutcome.STORED, sha256="short")
        assert reg.fetch_events() == []


def test_quarantined_event_round_trips() -> None:
    with Registry(":memory:") as reg:
        reg.record_fetch_event(
            "l", FetchOutcome.QUARANTINED, document_id="d", sha256=HASH_A, detail="not_pdf: no header"
        )
        (event,) = reg.fetch_events()
        assert event.outcome is FetchOutcome.QUARANTINED
        assert event.detail == "not_pdf: no header"
        assert event.version_no is None


def test_quarantined_event_in_file_migrated_to_0001(tmp_path) -> None:
    path = tmp_path / "r.duckdb"
    with Registry(path) as reg:
        reg.record_fetch_event("l", FetchOutcome.QUARANTINED, sha256=HASH_A)
    with Registry(path) as reg:
        assert [e.outcome for e in reg.fetch_events()] == [FetchOutcome.QUARANTINED]
