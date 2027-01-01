from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from rag.adapters.dropfolder import DropFolderConnector
from rag.ports.source_connector import SourceConnector, SourceError, SourceNotFound


def _write(root: Path, name: str, data: bytes = b"x") -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    directory = tmp_path / "landing"
    directory.mkdir()
    return directory


def test_is_a_source_connector(root: Path) -> None:
    assert isinstance(DropFolderConnector(root), SourceConnector)


def test_nested_files_get_relative_names_sorted(root: Path) -> None:
    _write(root, "rbi/a.pdf")
    _write(root, "certin/b.pdf")

    names = [c.name for c in DropFolderConnector(root).discover()]

    assert names == ["certin/b.pdf", "rbi/a.pdf"]


def test_candidate_fields(root: Path) -> None:
    path = _write(root, "rbi/a.pdf", b"12345")
    os.utime(path, (1_700_000_000, 1_700_000_000))

    (candidate,) = DropFolderConnector(root).discover()

    assert candidate.locator == str(path.resolve())
    assert candidate.size_bytes == 5
    assert candidate.modified_at == datetime.fromtimestamp(1_700_000_000, tz=UTC)


def test_hidden_files_and_directories_are_skipped(root: Path) -> None:
    _write(root, ".DS_Store")
    _write(root, "rbi/.hidden.pdf")
    _write(root, ".cache/c.pdf")
    _write(root, "rbi/a.pdf")

    names = [c.name for c in DropFolderConnector(root).discover()]

    assert names == ["rbi/a.pdf"]


def test_empty_root_returns_empty_list(root: Path) -> None:
    assert DropFolderConnector(root).discover() == []


def test_symlink_pointing_outside_root_is_skipped(root: Path, tmp_path: Path) -> None:
    outside = _write(tmp_path, "outside.pdf")
    (root / "link.pdf").symlink_to(outside)
    _write(root, "a.pdf")

    names = [c.name for c in DropFolderConnector(root).discover()]

    assert names == ["a.pdf"]


def test_fetch_returns_exact_bytes(root: Path) -> None:
    data = b"%PDF-1.4\x00\xff\r\n binary"
    _write(root, "a.pdf", data)
    connector = DropFolderConnector(root)

    item = connector.fetch(connector.discover()[0])

    assert item.data == data
    assert isinstance(item.data, bytes)
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in item.headers.items())


def test_fetch_headers_carry_last_modified(root: Path) -> None:
    path = _write(root, "a.pdf")
    os.utime(path, (1_700_000_000, 1_700_000_000))
    connector = DropFolderConnector(root)

    item = connector.fetch(connector.discover()[0])

    assert item.headers == {"Last-Modified": "Tue, 14 Nov 2023 22:13:20 GMT"}


def test_connector_does_not_modify_the_folder(root: Path) -> None:
    _write(root, "rbi/a.pdf", b"one")
    _write(root, "b.pdf", b"two")

    def snapshot() -> dict[str, tuple[bytes, int]]:
        return {
            p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*")
            if p.is_file()
        }

    before = snapshot()
    connector = DropFolderConnector(root)
    for candidate in connector.discover():
        connector.fetch(candidate)

    assert snapshot() == before


def test_vanished_file_raises_source_not_found_with_cause(root: Path) -> None:
    path = _write(root, "a.pdf")
    connector = DropFolderConnector(root)
    candidate = connector.discover()[0]
    path.unlink()

    with pytest.raises(SourceNotFound) as exc:
        connector.fetch(candidate)

    assert isinstance(exc.value.__cause__, OSError)


def test_missing_root_raises_source_error_naming_path(tmp_path: Path) -> None:
    missing = tmp_path / "nope"

    with pytest.raises(SourceError) as exc:
        DropFolderConnector(missing).discover()

    assert str(missing) in str(exc.value)
