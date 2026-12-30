from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from rag.ports import TelemetryEvent
from rag.telemetry import JsonlTelemetrySink


def _event(model: str = "m") -> TelemetryEvent:
    return TelemetryEvent(
        ts="2026-12-30T00:00:00.000+00:00",
        stage="llm",
        model=model,
        status="ok",
        latency_ms=12.5,
        prompt_tokens=3,
        completion_tokens=4,
    )


def test_appends_one_json_line_per_event(tmp_path: Path) -> None:
    path = tmp_path / "calls.jsonl"
    sink = JsonlTelemetrySink(path)
    sink.emit(_event("a"))
    sink.emit(_event("b"))
    lines = path.read_text().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["model"] == "a"
    assert first["stage"] == "llm"
    assert first["latency_ms"] == 12.5
    assert first["completion_tokens"] == 4
    assert json.loads(lines[1])["model"] == "b"


def test_creates_parent_directory(tmp_path: Path) -> None:
    path = tmp_path / "deep" / "results" / "calls.jsonl"
    JsonlTelemetrySink(path).emit(_event())
    assert path.is_file()


def test_write_failure_is_swallowed(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    JsonlTelemetrySink(blocker / "calls.jsonl").emit(_event())
    assert "could not write telemetry" in caplog.text


def test_event_has_no_text_fields() -> None:
    names = {f.name for f in dataclasses.fields(TelemetryEvent)}
    assert names.isdisjoint({"prompt", "input", "text", "answer", "response", "texts"})
