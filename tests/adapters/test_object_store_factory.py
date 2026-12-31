from __future__ import annotations

from pathlib import Path

from rag.adapters.localfs import LocalFsStore
from rag.adapters.object_store_factory import build_object_store
from rag.adapters.s3 import S3ObjectStore
from rag.config import LocalFsSettings, S3Settings, StoreSettings


def test_localfs_backend(tmp_path: Path) -> None:
    store = build_object_store(StoreSettings(localfs=LocalFsSettings(root=tmp_path)))

    assert isinstance(store, LocalFsStore)


def test_s3_backend(monkeypatch) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    settings = StoreSettings(
        backend="s3", s3=S3Settings(bucket="b", endpoint_url="http://localhost:5000")
    )

    assert isinstance(build_object_store(settings), S3ObjectStore)
