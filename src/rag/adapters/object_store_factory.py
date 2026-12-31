from __future__ import annotations

from rag.adapters.localfs import LocalFsStore
from rag.adapters.s3 import S3ObjectStore
from rag.config import StoreSettings
from rag.ports.object_store import ObjectStore


def build_object_store(settings: StoreSettings) -> ObjectStore:
    if settings.backend == "s3":
        assert settings.s3 is not None  # enforced by StoreSettings validation
        return S3ObjectStore(
            bucket=settings.s3.bucket,
            endpoint_url=settings.s3.endpoint_url,
            region=settings.s3.region,
        )
    return LocalFsStore(settings.localfs.root)
