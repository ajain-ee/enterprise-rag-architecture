from __future__ import annotations

import csv
from collections.abc import Callable
from pathlib import Path

from rag.core.corpus import MANIFEST_COLUMNS

RowFactory = Callable[..., dict[str, str]]
WriteManifest = Callable[[list[dict[str, str]]], Path]


def make_row(**overrides: str) -> dict[str, str]:
    base = {
        "document_id": "rbi-sample-md-2025",
        "title": "Sample Master Direction",
        "issuer": "RBI",
        "filename": "rbi/SAMPLE.pdf",
        "source_page_url": "https://www.rbi.org.in/page",
        "source_pdf_url": "https://rbidocs.rbi.org.in/SAMPLE.PDF",
        "issue_date": "2025-01-10",
        "effective_date": "2025-01-10",
        "version": "2025",
        "relation": "",
        "relates_to": "",
        "status": "active",
        "retrieved_on": "2026-12-30",
        "terms_note": "RBI-COPYRIGHT-POLICY",
    }
    base.update(overrides)
    return base


def write_rows(path: Path, rows: list[dict[str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path
