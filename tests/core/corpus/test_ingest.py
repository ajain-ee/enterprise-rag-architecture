from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from registry_helpers import FIXED, real_rows

from rag.adapters.dropfolder import DropFolderConnector
from rag.adapters.localfs import LocalFsStore
from rag.core.corpus import (
    DocumentRecord,
    FetchOutcome,
    GateRejection,
    QuarantineReason,
    Registry,
    RegistryError,
    ingest,
)
from rag.core.corpus.ingest import object_key, sha256_hex
from rag.ports.object_store import ObjectStore, ObjectStoreError
from rag.ports.source_connector import (
    Candidate,
    FetchedItem,
    SourceConnector,
    SourceError,
)

ROWS = real_rows()
A, B, C = ROWS[0], ROWS[1], ROWS[2]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def land(root: Path, row, data: bytes) -> Path:
    path = root / row.filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


class FlakyRegistry(Registry):
    """Registry whose writes can be made to fail or misbehave on demand."""

    fail_record_version = 0
    fail_record_event = False
    bump_before_record = False

    def record_version(self, document_id, sha256, size_bytes, object_key):
        if self.fail_record_version:
            self.fail_record_version -= 1
            raise RegistryError("boom")
        if self.bump_before_record:
            super().record_version(document_id, "f" * 64, 1, "other")
        return super().record_version(document_id, sha256, size_bytes, object_key)

    def record_fetch_event(self, *args, **kwargs):
        if self.fail_record_event:
            raise RegistryError("cannot log")
        return super().record_fetch_event(*args, **kwargs)


class FailingPutStore(ObjectStore):
    def __init__(self, inner: ObjectStore) -> None:
        self._inner = inner

    def put(self, key, data):
        self._inner.put(key, data)

    def put_if_absent(self, key, data):
        raise ObjectStoreError("store down")

    def get(self, key):
        return self._inner.get(key)

    def exists(self, key):
        return self._inner.exists(key)

    def list(self, prefix=""):
        return self._inner.list(prefix)

    def delete(self, key):
        self._inner.delete(key)


class UnreadableConnector(SourceConnector):
    def __init__(self, inner: SourceConnector, bad_name: str) -> None:
        self._inner = inner
        self._bad = bad_name

    def discover(self):
        return self._inner.discover()

    def fetch(self, candidate: Candidate) -> FetchedItem:
        if candidate.name == self._bad:
            raise SourceError("cannot read")
        return self._inner.fetch(candidate)


@pytest.fixture
def reg():
    with FlakyRegistry(":memory:", clock=lambda: FIXED) as r:
        r.sync_manifest(ROWS)
        yield r


@pytest.fixture
def store(tmp_path: Path) -> LocalFsStore:
    return LocalFsStore(tmp_path / "store")


@pytest.fixture
def landing(tmp_path: Path) -> Path:
    return tmp_path / "landing"


def run(reg, store, landing, **kwargs):
    return ingest(reg, store, DropFolderConnector(landing), **kwargs)


def doc(reg: Registry, document_id: str) -> DocumentRecord:
    return next(d for d in reg.list_documents() if d.document_id == document_id)


# ---- 3.1 pure helpers -------------------------------------------------------


def test_sha256_hex_is_lowercase_hex() -> None:
    assert sha256_hex(b"abc") == hashlib.sha256(b"abc").hexdigest()
    assert sha256_hex(b"") == hashlib.sha256(b"").hexdigest()


def test_object_key_uses_source_slug_id_and_extension(reg: Registry) -> None:
    rbi = doc(reg, A.document_id)
    assert object_key(rbi, 1) == f"raw/rbi/{A.document_id}/v1.pdf"
    cert = next(d for d in reg.list_documents() if d.issuer == "CERT-In")
    assert object_key(cert, 3) == f"raw/certin/{cert.document_id}/v3.pdf"


def test_object_key_lowercases_extension(reg: Registry) -> None:
    upper = DocumentRecord(**{**doc(reg, A.document_id).__dict__, "filename": "rbi/X.PDF"})
    assert object_key(upper, 2).endswith("/v2.pdf")


# ---- 3.3 matching -----------------------------------------------------------


def test_unmatched_file_is_unregistered_and_not_stored(reg, store, landing) -> None:
    (landing / "rbi").mkdir(parents=True)
    (landing / "rbi" / "unknown.pdf").write_bytes(b"x")

    result = run(reg, store, landing)

    assert result.unregistered == 1 and result.stored == 0
    assert result.unregistered_names == ("rbi/unknown.pdf",)
    assert store.list("") == []
    (event,) = reg.fetch_events()
    assert event.outcome is FetchOutcome.UNREGISTERED
    assert event.document_id is None
    assert event.locator.endswith("rbi/unknown.pdf")


def test_case_difference_is_not_a_match(reg, store, landing) -> None:
    path = landing / A.filename.swapcase()
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x")

    result = run(reg, store, landing)

    assert result.unregistered == 1
    assert result.documents_without_file == 25


def test_documents_without_file_are_counted(reg, store, landing) -> None:
    for row in (A, B, C):
        land(landing, row, b"%PDF " + row.document_id.encode())

    result = run(reg, store, landing)

    assert result.stored == 3
    assert result.documents_without_file == 22


def test_empty_registry_makes_every_file_unregistered(store, landing) -> None:
    land(landing, A, b"x")
    with Registry(":memory:") as empty:
        result = run(empty, store, landing)

    assert result.unregistered == 1 and result.stored == 0
    assert result.documents_without_file == 0


# ---- 3.4 change detection ---------------------------------------------------


def test_first_ingest_writes_v1_and_a_version_row(reg, store, landing) -> None:
    land(landing, A, b"%PDF one")

    result = run(reg, store, landing)

    key = f"raw/rbi/{A.document_id}/v1.pdf"
    assert result.stored == 1
    assert store.get(key) == b"%PDF one"
    version = reg.latest_version(A.document_id)
    assert (version.version_no, version.sha256, version.size_bytes, version.object_key) == (
        1,
        sha(b"%PDF one"),
        8,
        key,
    )
    (event,) = reg.fetch_events()
    assert event.outcome is FetchOutcome.STORED
    assert (event.document_id, event.version_no, event.sha256) == (A.document_id, 1, sha(b"%PDF one"))


def test_second_run_changes_nothing(reg, store, landing) -> None:
    for row in (A, B):
        land(landing, row, b"%PDF " + row.document_id.encode())
    run(reg, store, landing)
    keys_before = store.list("")
    versions_before = {r.document_id: reg.versions(r.document_id) for r in (A, B)}

    result = run(reg, store, landing)

    assert result.unchanged == 2 and result.stored == 0
    assert store.list("") == keys_before
    assert {r.document_id: reg.versions(r.document_id) for r in (A, B)} == versions_before
    outcomes = [e.outcome for e in reg.fetch_events()]
    assert outcomes.count(FetchOutcome.UNCHANGED) == 2


def test_edit_in_place_becomes_v2_and_v1_stays_readable(reg, store, landing) -> None:
    land(landing, A, b"original")
    run(reg, store, landing)
    land(landing, A, b"edited")

    result = run(reg, store, landing)

    assert result.stored == 1
    assert reg.latest_version(A.document_id).version_no == 2
    assert reg.latest_version(A.document_id).sha256 == sha(b"edited")
    assert store.get(f"raw/rbi/{A.document_id}/v2.pdf") == b"edited"
    assert store.get(f"raw/rbi/{A.document_id}/v1.pdf") == b"original"


def test_reverting_to_earlier_bytes_is_a_new_version(reg, store, landing) -> None:
    for data in (b"A", b"B", b"A"):
        land(landing, A, data)
        run(reg, store, landing)

    versions = reg.versions(A.document_id)
    assert [v.version_no for v in versions] == [1, 2, 3]
    assert versions[0].sha256 == versions[2].sha256
    assert versions[2].object_key.endswith("/v3.pdf")


def test_empty_file_is_stored(reg, store, landing) -> None:
    land(landing, A, b"")

    result = run(reg, store, landing)

    assert result.stored == 1
    version = reg.latest_version(A.document_id)
    assert version.size_bytes == 0 and version.sha256 == sha(b"")


# ---- 3.5 crash recovery -----------------------------------------------------


def test_record_version_failure_leaves_object_and_no_row_then_run_adopts(reg, store, landing) -> None:
    land(landing, A, b"bytes")
    reg.fail_record_version = 1

    first = run(reg, store, landing)

    key = f"raw/rbi/{A.document_id}/v1.pdf"
    assert first.failed == 1
    assert store.get(key) == b"bytes"
    assert reg.versions(A.document_id) == []

    second = run(reg, store, landing)

    assert second.stored == 1
    (item,) = second.items
    assert "adopted" in (item.detail or "")
    assert reg.latest_version(A.document_id).object_key == key
    assert store.get(key) == b"bytes"
    events = [e for e in reg.fetch_events() if e.outcome is FetchOutcome.STORED]
    assert len(events) == 1 and "adopted" in (events[0].detail or "")


def test_conflicting_object_at_next_key_fails_and_is_untouched(reg, store, landing) -> None:
    key = f"raw/rbi/{A.document_id}/v1.pdf"
    store.put(key, b"someone else")
    land(landing, A, b"mine")

    result = run(reg, store, landing)

    assert result.failed == 1
    (item,) = result.failed_items
    assert key in (item.detail or "")
    assert store.get(key) == b"someone else"
    assert reg.versions(A.document_id) == []
    (event,) = reg.fetch_events()
    assert event.outcome is FetchOutcome.FAILED and key in (event.detail or "")


def test_store_error_records_no_version(reg, store, landing) -> None:
    land(landing, A, b"x")

    result = run(reg, FailingPutStore(store), landing)

    assert result.failed == 1
    assert reg.versions(A.document_id) == []
    assert "store down" in (result.failed_items[0].detail or "")


def test_version_number_mismatch_is_failed(reg, store, landing) -> None:
    land(landing, A, b"x")
    reg.bump_before_record = True

    result = run(reg, store, landing)

    assert result.failed == 1
    detail = result.failed_items[0].detail or ""
    assert "1" in detail and "2" in detail


# ---- 3.6 the run ------------------------------------------------------------


def test_one_unreadable_file_does_not_stop_the_run(reg, store, landing) -> None:
    for row in (A, B, C):
        land(landing, row, b"%PDF " + row.document_id.encode())
    connector = UnreadableConnector(DropFolderConnector(landing), B.filename)

    result = ingest(reg, store, connector)

    assert (result.stored, result.failed) == (2, 1)
    assert result.failed_items[0].name == B.filename
    assert "cannot read" in (result.failed_items[0].detail or "")


def test_exactly_one_event_per_candidate(reg, store, landing) -> None:
    land(landing, A, b"a")
    land(landing, B, b"b")
    (landing / "stray.pdf").write_bytes(b"s")
    run(reg, store, landing)
    before = len(reg.fetch_events())

    result = run(reg, store, landing)

    assert len(result.items) == 3
    assert len(reg.fetch_events()) - before == 3


def test_event_failure_aborts_the_run(reg, store, landing) -> None:
    land(landing, A, b"a")
    reg.fail_record_event = True

    with pytest.raises(RegistryError):
        run(reg, store, landing)


def test_ingest_leaves_documents_untouched(reg, store, landing) -> None:
    land(landing, A, b"a")
    before = reg.list_documents()

    run(reg, store, landing)

    assert reg.list_documents() == before


def test_counts_match_events(reg, store, landing) -> None:
    land(landing, A, b"a")
    land(landing, B, b"b")
    land(landing, C, b"c")
    (landing / "stray.pdf").write_bytes(b"s")
    run(reg, store, landing)
    land(landing, A, b"a2")
    connector = UnreadableConnector(DropFolderConnector(landing), C.filename)

    result = ingest(reg, store, connector)

    assert (result.stored, result.unchanged, result.unregistered, result.failed) == (1, 1, 1, 1)
    assert len(reg.fetch_events()) == 4 + 4


# ---- 3.1 gates and quarantine ------------------------------------------------


def reject(code: QuarantineReason = QuarantineReason.NOT_PDF, message: str = "nope"):
    return lambda _c, _d: GateRejection(code, message)


def qkey(document_id: str, data: bytes, source: str = "rbi") -> str:
    return f"quarantine/{source}/{document_id}/{sha(data)}.bin"


def test_default_has_no_gates_and_stores_non_pdf_bytes(reg, store, landing) -> None:
    land(landing, A, b"<html>not a pdf</html>")

    assert run(reg, store, landing).stored == 1


def test_rejecting_gate_quarantines_and_blocks_raw(reg, store, landing) -> None:
    land(landing, A, b"x")
    land(landing, B, b"y")

    result = run(reg, store, landing, gates=(reject(),))

    assert (result.quarantined, result.stored, result.failed) == (2, 0, 0)
    assert not any(k.startswith("raw/") for k in store.list(""))
    assert reg.versions(A.document_id) == []
    assert all(e.outcome is FetchOutcome.QUARANTINED for e in reg.fetch_events())


def test_quarantine_object_holds_exact_bytes_and_event_has_code(reg, store, landing) -> None:
    land(landing, A, b"<html>denied</html>")

    run(reg, store, landing, gates=(reject(QuarantineReason.NOT_PDF, "no header"),))

    assert store.get(qkey(A.document_id, b"<html>denied</html>")) == b"<html>denied</html>"
    (event,) = reg.fetch_events()
    assert event.outcome is FetchOutcome.QUARANTINED
    assert event.detail == "not_pdf: no header"
    assert event.document_id == A.document_id
    assert event.sha256 == sha(b"<html>denied</html>")
    assert event.version_no is None


def test_source_slug_in_quarantine_key_matches_raw_rule(reg, store, landing) -> None:
    cert = next(r for r in ROWS if r.issuer == "CERT-In")
    land(landing, cert, b"bad")

    run(reg, store, landing, gates=(reject(),))

    assert store.list("quarantine/") == [qkey(cert.document_id, b"bad", "certin")]


def test_same_bad_file_again_writes_nothing_new(reg, store, landing) -> None:
    land(landing, A, b"bad")
    run(reg, store, landing, gates=(reject(),))
    before = store.list("")

    result = run(reg, store, landing, gates=(reject(),))

    assert result.quarantined == 1
    assert store.list("") == before
    assert [e.outcome for e in reg.fetch_events()] == [FetchOutcome.QUARANTINED] * 2


def test_different_bad_bytes_do_not_overwrite(reg, store, landing) -> None:
    land(landing, A, b"bad one")
    run(reg, store, landing, gates=(reject(),))
    land(landing, A, b"bad two")
    run(reg, store, landing, gates=(reject(),))

    assert store.get(qkey(A.document_id, b"bad one")) == b"bad one"
    assert store.get(qkey(A.document_id, b"bad two")) == b"bad two"


def test_corrected_file_ingests_as_v1_and_quarantine_remains(reg, store, landing) -> None:
    land(landing, A, b"bad")
    gate = lambda _c, d: GateRejection(QuarantineReason.NOT_PDF, "x") if d == b"bad" else None
    run(reg, store, landing, gates=(gate,))
    land(landing, A, b"good")

    result = run(reg, store, landing, gates=(gate,))

    assert result.stored == 1
    assert reg.latest_version(A.document_id).version_no == 1
    assert store.exists(qkey(A.document_id, b"bad"))


def test_bad_file_after_v1_leaves_v1_intact(reg, store, landing) -> None:
    land(landing, A, b"good")
    run(reg, store, landing)
    land(landing, A, b"bad")
    gate = lambda _c, d: GateRejection(QuarantineReason.UNREADABLE, "x") if d == b"bad" else None

    result = run(reg, store, landing, gates=(gate,))

    assert result.quarantined == 1
    assert reg.latest_version(A.document_id).version_no == 1
    assert store.get(f"raw/rbi/{A.document_id}/v1.pdf") == b"good"
    assert store.exists(qkey(A.document_id, b"bad"))


def test_quarantine_write_failure_is_failed_with_no_event_of_quarantine(reg, store, landing) -> None:
    land(landing, A, b"bad")

    result = run(reg, store, landing, gates=(reject(),))  # baseline
    assert result.quarantined == 1

    land(landing, B, b"bad")
    result = ingest(reg, FailingPutStore(store), DropFolderConnector(landing), gates=(reject(),))

    failed = [i for i in result.items if i.outcome is FetchOutcome.FAILED]
    assert {i.name for i in failed} == {A.filename, B.filename}
    assert all("store down" in (i.detail or "") for i in failed)
    assert len([e for e in reg.fetch_events() if e.outcome is FetchOutcome.QUARANTINED]) == 1


def test_gates_run_in_order_and_stop_at_first_rejection(reg, store, landing) -> None:
    land(landing, A, b"x")
    calls: list[str] = []

    def first(_c: Candidate, _d: bytes) -> GateRejection | None:
        calls.append("first")
        return GateRejection(QuarantineReason.NOT_PDF, "no")

    def second(_c: Candidate, _d: bytes) -> GateRejection | None:
        calls.append("second")
        return None

    run(reg, store, landing, gates=(first, second))

    assert calls == ["first"]


def test_passing_gate_lets_the_file_through(reg, store, landing) -> None:
    land(landing, A, b"x")

    result = run(reg, store, landing, gates=(lambda _c, _d: None,))

    assert result.stored == 1


def test_gates_do_not_see_unregistered_files(reg, store, landing) -> None:
    (landing / "rbi").mkdir(parents=True)
    (landing / "rbi" / "stranger.pdf").write_bytes(b"x")
    seen: list[str] = []

    def gate(c: Candidate, _d: bytes) -> GateRejection | None:
        seen.append(c.name)
        return None

    run(reg, store, landing, gates=(gate,))

    assert seen == []


def test_one_quarantined_among_three_does_not_stop_the_run(reg, store, landing) -> None:
    for row in (A, B, C):
        land(landing, row, b"ok")
    land(landing, B, b"bad")
    gate = lambda _c, d: GateRejection(QuarantineReason.NOT_PDF, "x") if d == b"bad" else None

    result = run(reg, store, landing, gates=(gate,))

    assert (result.stored, result.quarantined) == (2, 1)
    assert len(reg.fetch_events()) == 3
    assert [i.name for i in result.quarantined_items] == [B.filename]
    assert result.quarantined_items[0].detail == "not_pdf: x"


def test_counts_match_events_with_every_outcome(reg, store, landing) -> None:
    land(landing, A, b"same")
    land(landing, B, b"bad")
    land(landing, C, b"other")
    (landing / "rbi" / "stranger.pdf").write_bytes(b"x")
    run(reg, store, landing)  # A, B, C stored
    land(landing, B, b"bad2")
    land(landing, C, b"\x00")
    gate = lambda _c, d: GateRejection(QuarantineReason.NOT_PDF, "x") if d == b"bad2" else None
    flaky = UnreadableConnector(DropFolderConnector(landing), C.filename)
    before = len(reg.fetch_events())

    result = ingest(reg, store, flaky, gates=(gate,))

    assert (result.stored, result.unchanged, result.unregistered, result.quarantined, result.failed) == (
        0, 1, 1, 1, 1,
    )  # fmt: skip
    assert len(reg.fetch_events()) - before == 4
