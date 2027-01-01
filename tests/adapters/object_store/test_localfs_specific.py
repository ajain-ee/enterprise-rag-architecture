from __future__ import annotations

import os
from pathlib import Path

import pytest

from rag.adapters.localfs import LocalFsStore
from rag.ports.object_store import InvalidKey, ObjectStoreError


@pytest.fixture
def store(tmp_path: Path) -> LocalFsStore:
    return LocalFsStore(tmp_path / "store")


@pytest.mark.parametrize("key", ["../outside", "raw/../../outside", "/abs", "", "raw//a", "a\\b"])
def test_unsafe_keys_are_rejected(store: LocalFsStore, tmp_path: Path, key: str) -> None:
    with pytest.raises(InvalidKey):
        store.put(key, b"x")

    assert not (tmp_path / "outside").exists()


def test_symlink_escape_is_rejected(store: LocalFsStore, tmp_path: Path) -> None:
    store.put("raw/a", b"x")
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (tmp_path / "store" / "link").symlink_to(outside, target_is_directory=True)

    with pytest.raises(InvalidKey):
        store.put("link/stolen", b"x")

    assert not (outside / "stolen").exists()


def test_interrupted_write_leaves_nothing_visible(
    store: LocalFsStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.put("raw/a", b"old")

    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk went away")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(ObjectStoreError) as exc:
        store.put("raw/a", b"new")
    monkeypatch.undo()

    assert isinstance(exc.value.__cause__, OSError)
    assert store.get("raw/a") == b"old"
    assert store.list("") == ["raw/a"]
    assert [p.name for p in (tmp_path / "store" / "raw").iterdir()] == ["a"]


def test_interrupted_first_write_creates_no_object(
    store: LocalFsStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(os, "replace", lambda *_a, **_k: (_ for _ in ()).throw(OSError("x")))

    with pytest.raises(ObjectStoreError):
        store.put("raw/new", b"data")
    monkeypatch.undo()

    assert not store.exists("raw/new")
    assert store.list("") == []


def test_temp_files_are_not_listed(store: LocalFsStore, tmp_path: Path) -> None:
    store.put("raw/a", b"x")
    (tmp_path / "store" / "raw" / ".objstore-tmp-abc").write_bytes(b"partial")

    assert store.list("") == ["raw/a"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_permission_failure_is_wrapped(store: LocalFsStore, tmp_path: Path) -> None:
    root = tmp_path / "store"
    root.mkdir()
    root.chmod(0o500)
    try:
        with pytest.raises(ObjectStoreError) as exc:
            store.put("raw/a", b"x")
    finally:
        root.chmod(0o700)

    assert isinstance(exc.value.__cause__, OSError)


def test_put_if_absent_failure_mid_write_leaves_nothing(
    store: LocalFsStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk went away")

    monkeypatch.setattr(os, "link", boom)
    with pytest.raises(ObjectStoreError) as exc:
        store.put_if_absent("raw/a", b"new")
    monkeypatch.undo()

    assert isinstance(exc.value.__cause__, OSError)
    assert not store.exists("raw/a")
    assert store.list("") == []
    assert [p.name for p in (tmp_path / "store" / "raw").iterdir()] == []


def test_put_if_absent_losing_create_leaves_no_temp_file(store: LocalFsStore, tmp_path: Path) -> None:
    store.put("raw/a", b"original")

    assert store.put_if_absent("raw/a", b"other") is False

    assert store.get("raw/a") == b"original"
    assert [p.name for p in (tmp_path / "store" / "raw").iterdir()] == ["a"]


@pytest.mark.parametrize("key", ["../outside", "raw/../../outside", "/abs", "", "raw//a", "a\\b"])
def test_put_if_absent_rejects_unsafe_keys(store: LocalFsStore, tmp_path: Path, key: str) -> None:
    with pytest.raises(InvalidKey):
        store.put_if_absent(key, b"x")

    assert not (tmp_path / "outside").exists()
