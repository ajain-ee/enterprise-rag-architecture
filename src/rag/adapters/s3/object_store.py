from __future__ import annotations

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from rag.ports.object_store import ObjectNotFound, ObjectStore, ObjectStoreError


class S3ObjectStore(ObjectStore):
    """ObjectStore on any S3-compatible endpoint, using boto3's default credentials."""

    def __init__(
        self,
        bucket: str,
        endpoint_url: str | None = None,
        region: str | None = None,
    ) -> None:
        self._bucket = bucket
        self._client = boto3.client("s3", endpoint_url=endpoint_url, region_name=region)

    def put(self, key: str, data: bytes) -> None:
        try:
            self._client.put_object(Bucket=self._bucket, Key=key, Body=data)
        except (ClientError, BotoCoreError) as err:
            raise ObjectStoreError(f"put failed for {key!r}: {err}") from err

    def put_if_absent(self, key: str, data: bytes) -> bool:
        try:
            self._client.put_object(Bucket=self._bucket, Key=key, Body=data, IfNoneMatch="*")
        except ClientError as err:
            if err.response.get("Error", {}).get("Code") == "PreconditionFailed":
                return False
            raise ObjectStoreError(f"put_if_absent failed for {key!r}: {err}") from err
        except BotoCoreError as err:
            raise ObjectStoreError(f"put_if_absent failed for {key!r}: {err}") from err
        return True

    def get(self, key: str) -> bytes:
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=key)
            return response["Body"].read()
        except ClientError as err:
            if err.response.get("Error", {}).get("Code") == "NoSuchKey":
                raise ObjectNotFound(key) from err
            raise ObjectStoreError(f"get failed for {key!r}: {err}") from err
        except BotoCoreError as err:
            raise ObjectStoreError(f"get failed for {key!r}: {err}") from err

    def exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as err:
            if err.response.get("Error", {}).get("Code") in ("404", "NoSuchKey"):
                return False
            raise ObjectStoreError(f"exists failed for {key!r}: {err}") from err
        except BotoCoreError as err:
            raise ObjectStoreError(f"exists failed for {key!r}: {err}") from err
        return True

    def list(self, prefix: str = "") -> list[str]:
        keys: list[str] = []
        try:
            paginator = self._client.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self._bucket, Prefix=prefix):
                keys.extend(item["Key"] for item in page.get("Contents", []))
        except (ClientError, BotoCoreError) as err:
            raise ObjectStoreError(f"list failed for {prefix!r}: {err}") from err
        return sorted(keys)

    def delete(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
        except (ClientError, BotoCoreError) as err:
            raise ObjectStoreError(f"delete failed for {key!r}: {err}") from err
