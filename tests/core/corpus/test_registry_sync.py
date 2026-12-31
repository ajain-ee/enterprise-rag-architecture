from __future__ import annotations

from registry_helpers import HASH_A, real_rows

from rag.core.corpus import Registry, Status


def test_committed_manifest_loads_25_rows() -> None:
    with Registry(":memory:") as reg:
        report = reg.sync_manifest(real_rows())
        assert (report.added, report.updated, report.unchanged) == (25, 0, 0)
        assert len(reg.list_documents()) == 25


def test_second_sync_is_noop_and_keeps_synced_at() -> None:
    rows = real_rows()
    with Registry(":memory:") as reg:
        reg.sync_manifest(rows)
        before = {d.document_id: d.synced_at for d in reg.list_documents()}
        report = reg.sync_manifest(rows)
        assert (report.added, report.updated, report.unchanged) == (0, 0, 25)
        assert {d.document_id: d.synced_at for d in reg.list_documents()} == before


def test_edited_status_updates_one_row() -> None:
    rows = real_rows()
    target = next(r for r in rows if r.status is Status.ACTIVE)
    edited = [r.model_copy(update={"status": Status.WITHDRAWN}) if r is target else r for r in rows]
    with Registry(":memory:") as reg:
        reg.sync_manifest(rows)
        report = reg.sync_manifest(edited)
        assert report.updated == 1
        doc = next(d for d in reg.list_documents() if d.document_id == target.document_id)
        assert doc.manifest_status == "withdrawn"


def test_removed_row_reported_and_version_survives() -> None:
    rows = real_rows()
    with Registry(":memory:") as reg:
        reg.sync_manifest(rows)
        reg.record_version(rows[0].document_id, HASH_A, 10, "raw/x/v1.pdf")
        report = reg.sync_manifest(rows[1:])
        assert report.not_in_manifest == (rows[0].document_id,)
        assert len(reg.list_documents()) == 25
        assert len(reg.versions(rows[0].document_id)) == 1
