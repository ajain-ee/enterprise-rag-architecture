from __future__ import annotations

from pathlib import Path

import pytest

from rag.config import ConfigError, load_config

BASE = """\
ollama:
  base_url: http://localhost:11434
  timeout_seconds: 30
llm:
  model: m
embedder:
  model: e
"""


def _load(tmp_path: Path, extra: str = ""):
    path = tmp_path / "config.yaml"
    path.write_text(BASE + extra, encoding="utf-8")
    return load_config(path)


def test_default_landing_dir_when_section_omitted(tmp_path: Path) -> None:
    assert _load(tmp_path).ingest.landing_dir == Path("data/landing")


def test_custom_landing_dir(tmp_path: Path) -> None:
    assert _load(tmp_path, "ingest:\n  landing_dir: var/inbox\n").ingest.landing_dir == Path("var/inbox")


def test_unknown_key_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="pattern"):
        _load(tmp_path, "ingest:\n  pattern: x\n")


def test_empty_landing_dir_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match=r"ingest\.landing_dir"):
        _load(tmp_path, 'ingest:\n  landing_dir: ""\n')
