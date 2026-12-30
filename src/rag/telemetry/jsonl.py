from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path

from rag.ports import TelemetryEvent, TelemetrySink

logger = logging.getLogger(__name__)

CALLS_PATH = Path("results/calls.jsonl")


class JsonlTelemetrySink(TelemetrySink):
    def __init__(self, path: Path) -> None:
        self._path = path

    def emit(self, event: TelemetryEvent) -> None:
        line = json.dumps(asdict(event), ensure_ascii=False) + "\n"
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as handle:
                handle.write(line)
        except OSError as exc:
            logger.warning("could not write telemetry to %s: %s", self._path, exc)


def default_sink() -> JsonlTelemetrySink:
    return JsonlTelemetrySink(CALLS_PATH)
