from __future__ import annotations

import os
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path

from rag.ports.source_connector import (
    Candidate,
    FetchedItem,
    SourceConnector,
    SourceError,
    SourceNotFound,
)


class DropFolderConnector(SourceConnector):
    """Lists and reads regular files under a root directory. Never writes to it."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def discover(self) -> list[Candidate]:
        if not self._root.is_dir():
            raise SourceError(f"landing directory is not a readable directory: {self._root}")
        root = self._root.resolve()
        candidates: list[Candidate] = []
        try:
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for filename in filenames:
                    if filename.startswith("."):
                        continue
                    path = Path(dirpath) / filename
                    resolved = path.resolve()
                    if not resolved.is_relative_to(root) or not resolved.is_file():
                        continue
                    stat = resolved.stat()
                    candidates.append(
                        Candidate(
                            locator=str(path),
                            name=path.relative_to(root).as_posix(),
                            size_bytes=stat.st_size,
                            modified_at=datetime.fromtimestamp(stat.st_mtime, tz=UTC),
                        )
                    )
        except OSError as err:
            raise SourceError(f"could not list {self._root}: {err}") from err
        return sorted(candidates, key=lambda c: c.name)

    def fetch(self, candidate: Candidate) -> FetchedItem:
        path = Path(candidate.locator)
        try:
            data = path.read_bytes()
            stat = path.stat()
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError) as err:
            raise SourceNotFound(candidate.locator) from err
        except OSError as err:
            raise SourceError(f"could not read {candidate.locator}: {err}") from err
        modified = datetime.fromtimestamp(stat.st_mtime, tz=UTC)
        return FetchedItem(data=data, headers={"Last-Modified": format_datetime(modified, usegmt=True)})
