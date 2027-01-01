from __future__ import annotations

import boto3
import pytest
from botocore.exceptions import ClientError

from rag.adapters.s3 import S3ObjectStore
from rag.ports.object_store import ObjectNotFound, ObjectStoreError


def _store(bucket: str, endpoint: str) -> S3ObjectStore:
    return S3ObjectStore(bucket=bucket, endpoint_url=endpoint, region="us-east-1")


def test_missing_bucket_is_wrapped_not_reported_as_not_found(moto_endpoint: str) -> None:
    store = _store("bucket-that-does-not-exist", moto_endpoint)

    with pytest.raises(ObjectStoreError) as exc:
        store.put("raw/a", b"x")

    assert not isinstance(exc.value, ObjectNotFound)
    assert isinstance(exc.value.__cause__, ClientError)
    assert exc.value.__cause__.response["Error"]["Code"] == "NoSuchBucket"


def test_get_in_missing_bucket_is_not_object_not_found(moto_endpoint: str) -> None:
    store = _store("bucket-that-does-not-exist", moto_endpoint)

    with pytest.raises(ObjectStoreError) as exc:
        store.get("raw/a")

    assert not isinstance(exc.value, ObjectNotFound)


def test_mapped_not_found_cause_is_client_error(moto_endpoint: str, bucket: str) -> None:
    with pytest.raises(ObjectNotFound) as exc:
        _store(bucket, moto_endpoint).get("raw/nope")

    assert isinstance(exc.value.__cause__, ClientError)
    assert exc.value.__cause__.response["Error"]["Code"] == "NoSuchKey"


def test_keys_outside_project_convention_are_stored(moto_endpoint: str, bucket: str) -> None:
    store = _store(bucket, moto_endpoint)

    store.put("raw//a", b"x")

    assert store.get("raw//a") == b"x"


def test_listing_beyond_one_page_is_complete_and_sorted(moto_endpoint: str, bucket: str) -> None:
    client = boto3.client("s3", endpoint_url=moto_endpoint, region_name="us-east-1")
    expected = sorted(f"bulk/{i:05d}" for i in range(1105))
    for key in expected:
        client.put_object(Bucket=bucket, Key=key, Body=b"")

    assert _store(bucket, moto_endpoint).list("bulk/") == expected


def test_unreachable_endpoint_is_wrapped() -> None:
    store = _store("b", "http://127.0.0.1:1")

    with pytest.raises(ObjectStoreError) as exc:
        store.get("raw/a")

    assert exc.value.__cause__ is not None


def test_put_if_absent_precondition_is_honoured(moto_endpoint: str, bucket: str) -> None:
    store = _store(bucket, moto_endpoint)

    assert store.put_if_absent("raw/a", b"one") is True
    assert store.put_if_absent("raw/a", b"two") is False
    assert store.get("raw/a") == b"one"


def test_put_if_absent_other_client_error_is_not_false(moto_endpoint: str) -> None:
    store = _store("bucket-that-does-not-exist", moto_endpoint)

    with pytest.raises(ObjectStoreError) as exc:
        store.put_if_absent("raw/a", b"x")

    assert not isinstance(exc.value, ObjectNotFound)
    assert isinstance(exc.value.__cause__, ClientError)
    assert exc.value.__cause__.response["Error"]["Code"] == "NoSuchBucket"
