from __future__ import annotations

import pytest

from rag.ports.object_store import ObjectNotFound, ObjectStore


def test_round_trip(object_store: ObjectStore) -> None:
    object_store.put("raw/a.pdf", b"hello")

    assert object_store.get("raw/a.pdf") == b"hello"


def test_empty_object(object_store: ObjectStore) -> None:
    object_store.put("raw/empty", b"")

    assert object_store.get("raw/empty") == b""
    assert object_store.exists("raw/empty")


def test_unicode_and_spaces_in_keys(object_store: ObjectStore) -> None:
    key = "raw/résumé 1.txt"
    object_store.put(key, b"x")

    assert object_store.get(key) == b"x"
    assert key in object_store.list("raw/")


def test_get_missing_raises_object_not_found_with_cause(object_store: ObjectStore) -> None:
    with pytest.raises(ObjectNotFound) as exc:
        object_store.get("raw/nope.pdf")

    assert isinstance(exc.value.__cause__, Exception)
    assert type(exc.value.__cause__).__module__ != "rag.ports.object_store"


def test_exists_lifecycle(object_store: ObjectStore) -> None:
    assert not object_store.exists("raw/a")
    object_store.put("raw/a", b"1")
    assert object_store.exists("raw/a")
    object_store.delete("raw/a")
    assert not object_store.exists("raw/a")


def test_put_overwrites(object_store: ObjectStore) -> None:
    object_store.put("raw/a", b"one")
    object_store.put("raw/a", b"two")

    assert object_store.get("raw/a") == b"two"


def test_put_if_absent_creates_free_key(object_store: ObjectStore) -> None:
    assert object_store.put_if_absent("raw/a", b"one") is True

    assert object_store.get("raw/a") == b"one"


def test_put_if_absent_does_not_replace(object_store: ObjectStore) -> None:
    assert object_store.put_if_absent("raw/a", b"one") is True
    assert object_store.put_if_absent("raw/a", b"two") is False

    assert object_store.get("raw/a") == b"one"


def test_put_if_absent_respects_key_from_plain_put(object_store: ObjectStore) -> None:
    object_store.put("raw/a", b"one")

    assert object_store.put_if_absent("raw/a", b"two") is False
    assert object_store.get("raw/a") == b"one"


def test_put_if_absent_stores_empty_data(object_store: ObjectStore) -> None:
    assert object_store.put_if_absent("raw/empty", b"") is True

    assert object_store.exists("raw/empty")
    assert object_store.get("raw/empty") == b""


def test_put_if_absent_after_delete_creates_again(object_store: ObjectStore) -> None:
    assert object_store.put_if_absent("raw/a", b"one") is True
    object_store.delete("raw/a")

    assert object_store.put_if_absent("raw/a", b"two") is True
    assert object_store.get("raw/a") == b"two"


def test_delete_missing_is_silent(object_store: ObjectStore) -> None:
    object_store.delete("raw/never-written")


def test_delete_removes_object(object_store: ObjectStore) -> None:
    object_store.put("raw/a", b"1")
    object_store.delete("raw/a")

    with pytest.raises(ObjectNotFound):
        object_store.get("raw/a")


def test_list_prefix_filter(object_store: ObjectStore) -> None:
    for key in ("raw/a", "raw/b", "quarantine/c"):
        object_store.put(key, b"x")

    assert object_store.list("raw/") == ["raw/a", "raw/b"]


def test_list_partial_name_prefix(object_store: ObjectStore) -> None:
    for key in ("raw/abc", "raw/abd", "raw/xyz"):
        object_store.put(key, b"x")

    assert object_store.list("raw/ab") == ["raw/abc", "raw/abd"]


def test_list_is_sorted_regardless_of_write_order(object_store: ObjectStore) -> None:
    for key in ("raw/c", "raw/a", "raw/b"):
        object_store.put(key, b"x")

    assert object_store.list("raw/") == ["raw/a", "raw/b", "raw/c"]


def test_list_empty_prefix_and_no_match(object_store: ObjectStore) -> None:
    object_store.put("raw/b", b"x")
    object_store.put("a/z", b"x")

    assert object_store.list("") == ["a/z", "raw/b"]
    assert object_store.list("zzz/") == []
