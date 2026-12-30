from __future__ import annotations

from pathlib import Path

import pytest

from rag.config import AppSettings
from rag.core.doctor import MIN_FREE_BYTES, Status, model_is_installed, run_checks
from rag.ports import CatalogError, ModelCatalog

GIB = 1024**3
VALID = """\
ollama:
  base_url: http://localhost:11434
  timeout_seconds: 30
llm:
  model: qwen3.5:4b
embedder:
  model: bge-m3
"""


class FakeCatalog(ModelCatalog):
    def __init__(self, models: list[str] | None = None, error: str | None = None) -> None:
        self.models = models or []
        self.error = error

    def list_models(self) -> list[str]:
        if self.error:
            raise CatalogError(self.error)
        return self.models


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(VALID)
    return path


def _run(config: Path, catalog: FakeCatalog, free: int = 50 * GIB) -> dict[str, object]:
    results = run_checks(
        config,
        catalog_factory=lambda settings: catalog,
        free_disk_bytes=lambda: free,
    )
    assert [r.name for r in results] == [
        "config", "ollama", "chat model", "embedding model", "disk",
    ]
    return {r.name: r for r in results}


def test_all_ok(config: Path) -> None:
    results = _run(config, FakeCatalog(["qwen3.5:4b", "bge-m3:latest"]))
    assert all(r.status is Status.OK for r in results.values())  # type: ignore[attr-defined]


def test_invalid_config_skips_dependents_but_runs_disk(tmp_path: Path) -> None:
    bad = tmp_path / "config.yaml"
    bad.write_text("llm: {}\n")
    results = _run(bad, FakeCatalog())
    assert results["config"].status is Status.FAIL  # type: ignore[attr-defined]
    for name in ("ollama", "chat model", "embedding model"):
        assert results[name].status is Status.SKIPPED  # type: ignore[attr-defined]
    assert results["disk"].status is Status.OK  # type: ignore[attr-defined]


def test_missing_config_file(tmp_path: Path) -> None:
    results = _run(tmp_path / "nope.yaml", FakeCatalog())
    assert results["config"].status is Status.FAIL  # type: ignore[attr-defined]
    assert "config file not found" in results["config"].detail  # type: ignore[attr-defined]


def test_ollama_down_skips_model_checks(config: Path) -> None:
    results = _run(config, FakeCatalog(error="cannot reach Ollama"))
    assert results["ollama"].status is Status.FAIL  # type: ignore[attr-defined]
    assert "ollama serve" in results["ollama"].fix  # type: ignore[attr-defined]
    assert results["chat model"].status is Status.SKIPPED  # type: ignore[attr-defined]
    assert results["embedding model"].status is Status.SKIPPED  # type: ignore[attr-defined]


def test_missing_chat_model_shows_pull_fix(config: Path) -> None:
    results = _run(config, FakeCatalog(["bge-m3:latest"]))
    assert results["chat model"].status is Status.FAIL  # type: ignore[attr-defined]
    assert results["chat model"].fix == "ollama pull qwen3.5:4b"  # type: ignore[attr-defined]
    assert results["embedding model"].status is Status.OK  # type: ignore[attr-defined]


def test_missing_embedding_model_shows_pull_fix(config: Path) -> None:
    results = _run(config, FakeCatalog(["qwen3.5:4b"]))
    assert results["embedding model"].fix == "ollama pull bge-m3"  # type: ignore[attr-defined]


def test_low_disk_fails(config: Path) -> None:
    results = _run(config, FakeCatalog(["qwen3.5:4b", "bge-m3"]), free=MIN_FREE_BYTES - 1)
    assert results["disk"].status is Status.FAIL  # type: ignore[attr-defined]
    assert "GiB free" in results["disk"].detail  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("configured", "installed", "expected"),
    [
        ("bge-m3", ["bge-m3:latest"], True),
        ("qwen3.5:4b", ["qwen3.5:4b"], True),
        ("qwen3.5:4b", ["qwen3.5:8b"], False),
        ("qwen3.5", ["qwen3.5:4b"], False),
        ("bge-m3:latest", ["bge-m3:latest"], True),
    ],
)
def test_model_matching(configured: str, installed: list[str], expected: bool) -> None:
    assert model_is_installed(configured, installed) is expected


def test_catalog_factory_receives_settings(config: Path) -> None:
    seen: list[AppSettings] = []

    def factory(settings: AppSettings) -> ModelCatalog:
        seen.append(settings)
        return FakeCatalog(["qwen3.5:4b", "bge-m3"])

    run_checks(config, catalog_factory=factory, free_disk_bytes=lambda: 50 * GIB)
    assert seen[0].llm.model == "qwen3.5:4b"
