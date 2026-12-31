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


def test_default_path_when_section_omitted(tmp_path: Path) -> None:
    assert _load(tmp_path).registry.path == Path("data/registry.duckdb")


def test_custom_path(tmp_path: Path) -> None:
    assert _load(tmp_path, "registry:\n  path: var/reg.duckdb\n").registry.path == Path("var/reg.duckdb")


def test_unknown_key_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="url"):
        _load(tmp_path, "registry:\n  url: x\n")


def test_empty_path_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match=r"registry\.path"):
        _load(tmp_path, 'registry:\n  path: ""\n')
