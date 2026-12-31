from __future__ import annotations

import pytest

from rag.ports import InvalidKey, ObjectNotFound, ObjectStoreError, validate_key


@pytest.mark.parametrize("key", ["raw/0f3a.pdf", "a", "quarantine/bad/x.pdf", "raw/résumé 1.txt"])
def test_valid_keys_pass(key: str) -> None:
    validate_key(key)


@pytest.mark.parametrize("key", ["", "/raw/a", "raw//a", "raw/../a", "raw/./a", "raw\\a", "raw/"])
def test_invalid_keys_raise(key: str) -> None:
    with pytest.raises(InvalidKey):
        validate_key(key)


def test_error_hierarchy() -> None:
    assert issubclass(ObjectNotFound, ObjectStoreError)
    assert issubclass(InvalidKey, ObjectStoreError)
