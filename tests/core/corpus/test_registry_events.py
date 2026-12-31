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
