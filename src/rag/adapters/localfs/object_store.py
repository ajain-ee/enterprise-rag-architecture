from __future__ import annotations

import os
import tempfile
from pathlib import Path

from rag.ports.object_store import (
    InvalidKey,
    ObjectNotFound,
    ObjectStore,
    ObjectStoreError,
    validate_key,
)

_TMP_PREFIX = ".objstore-tmp-"


class LocalFsStore(ObjectStore):
    """Stores each key as a file under ``root``."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        validate_key(key)
        path = (self._root / key).resolve()
        if not path.is_relative_to(self._root):
            raise InvalidKey(f"key resolves outside the store root: {key!r}")
        return path

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        tmp_name: str | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=_TMP_PREFIX)
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp_name, path)
            tmp_name = None
        except OSError as err:
            raise ObjectStoreError(f"put failed for {key!r}: {err}") from err
        finally:
            if tmp_name is not None:
                Path(tmp_name).unlink(missing_ok=True)

    def put_if_absent(self, key: str, data: bytes) -> bool:
        path = self._path(key)
        tmp_name: str | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=_TMP_PREFIX)
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            try:
                os.link(tmp_name, path)
            except FileExistsError:
                return False
            return True
        except OSError as err:
            raise ObjectStoreError(f"put_if_absent failed for {key!r}: {err}") from err
        finally:
            if tmp_name is not None:
                Path(tmp_name).unlink(missing_ok=True)

    def get(self, key: str) -> bytes:
        path = self._path(key)
        try:
            return path.read_bytes()
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError) as err:
            raise ObjectNotFound(key) from err
        except OSError as err:
            raise ObjectStoreError(f"get failed for {key!r}: {err}") from err

    def exists(self, key: str) -> bool:
        path = self._path(key)
        try:
            return path.is_file()
        except OSError as err:
            raise ObjectStoreError(f"exists failed for {key!r}: {err}") from err

    def list(self, prefix: str = "") -> list[str]:
        keys: list[str] = []
        try:
            for dirpath, _dirnames, filenames in os.walk(self._root):
                for name in filenames:
                    if name.startswith(_TMP_PREFIX):
                        continue
                    rel = (Path(dirpath) / name).relative_to(self._root).as_posix()
                    if rel.startswith(prefix):
                        keys.append(rel)
        except OSError as err:
            raise ObjectStoreError(f"list failed for {prefix!r}: {err}") from err
        return sorted(keys)

    def delete(self, key: str) -> None:
        path = self._path(key)
        try:
            path.unlink(missing_ok=True)
        except (IsADirectoryError, NotADirectoryError):
            return
        except OSError as err:
            raise ObjectStoreError(f"delete failed for {key!r}: {err}") from err
