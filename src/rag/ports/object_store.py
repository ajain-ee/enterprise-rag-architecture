from __future__ import annotations

from abc import ABC, abstractmethod


class ObjectStoreError(Exception):
    """Raised when an object store call fails.

    Adapters raise this with ``from err`` so the provider exception stays
    available as ``__cause__``.
    """


class ObjectNotFound(ObjectStoreError):
    """Raised when ``get`` is called for a key that does not exist."""


class InvalidKey(ObjectStoreError):
    """Raised when a key breaks the project key convention (see ``validate_key``)."""


def validate_key(key: str) -> None:
    """Check ``key`` against the project key convention.

    Non-empty, ``/``-separated, no leading ``/``, no empty segment, no ``.`` or
    ``..`` segment, no backslash. This is a project rule, not an S3 requirement.
    """
    if not key:
        raise InvalidKey("key must not be empty")
    if "\\" in key:
        raise InvalidKey(f"key must not contain a backslash: {key!r}")
    if key.startswith("/"):
        raise InvalidKey(f"key must not start with '/': {key!r}")
    for segment in key.split("/"):
        if segment == "":
            raise InvalidKey(f"key must not contain an empty segment: {key!r}")
        if segment in (".", ".."):
            raise InvalidKey(f"key must not contain a '{segment}' segment: {key!r}")


class ObjectStore(ABC):
    @abstractmethod
    def put(self, key: str, data: bytes) -> None:
        """Store ``data`` under ``key``, replacing any existing object."""

    @abstractmethod
    def put_if_absent(self, key: str, data: bytes) -> bool:
        """Store ``data`` under ``key`` only if no object exists there.

        Returns ``True`` if the object was created, ``False`` if the key already
        held an object (which is left unchanged). The check and the write are one
        atomic operation. Any other failure raises ``ObjectStoreError``.
        """

    @abstractmethod
    def get(self, key: str) -> bytes:
        """Return the bytes under ``key``. Raises ``ObjectNotFound`` if missing."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Return whether ``key`` exists. Does not raise for a missing key."""

    @abstractmethod
    def list(self, prefix: str = "") -> list[str]:
        """Return keys starting with ``prefix`` (plain string match), sorted."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove ``key``. Succeeds silently if it does not exist."""
