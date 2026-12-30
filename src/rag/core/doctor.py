from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from rag.config import AppSettings, ConfigError, load_config
from rag.ports import CatalogError, ModelCatalog

MIN_FREE_BYTES = 5 * 1024**3


class Status(StrEnum):
    OK = "ok"
    FAIL = "fail"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str
    fix: str | None = None


def model_is_installed(configured: str, installed: list[str]) -> bool:
    """An untagged name matches ``<name>:latest``; a tagged name must match exactly."""
    wanted = configured if ":" in configured else f"{configured}:latest"
    return wanted in installed


def run_checks(
    config_path: Path,
    *,
    catalog_factory: Callable[[AppSettings], ModelCatalog],
    free_disk_bytes: Callable[[], int],
) -> list[CheckResult]:
    results: list[CheckResult] = []

    settings: AppSettings | None = None
    try:
        settings = load_config(config_path)
    except ConfigError as exc:
        results.append(
            CheckResult("config", Status.FAIL, str(exc), f"fix {config_path} and rerun")
        )
    else:
        results.append(CheckResult("config", Status.OK, f"{config_path} is valid"))

    installed: list[str] | None = None
    if settings is None:
        results.append(_skipped("ollama", "needs a valid config"))
    else:
        try:
            installed = catalog_factory(settings).list_models()
        except CatalogError as exc:
            results.append(
                CheckResult("ollama", Status.FAIL, str(exc), "start it with `ollama serve`")
            )
        else:
            results.append(
                CheckResult("ollama", Status.OK, f"reachable at {settings.ollama.base_url}")
            )

    for name, configured in (
        ("chat model", settings.llm.model if settings else None),
        ("embedding model", settings.embedder.model if settings else None),
    ):
        if configured is None:
            results.append(_skipped(name, "needs a valid config"))
        elif installed is None:
            results.append(_skipped(name, "needs Ollama to be reachable"))
        elif model_is_installed(configured, installed):
            results.append(CheckResult(name, Status.OK, f"{configured} is installed"))
        else:
            results.append(
                CheckResult(
                    name,
                    Status.FAIL,
                    f"{configured} is not installed",
                    f"ollama pull {configured}",
                )
            )

    free = free_disk_bytes()
    free_gib = free / 1024**3
    if free >= MIN_FREE_BYTES:
        results.append(CheckResult("disk", Status.OK, f"{free_gib:.1f} GiB free"))
    else:
        results.append(
            CheckResult(
                "disk",
                Status.FAIL,
                f"only {free_gib:.1f} GiB free (need {MIN_FREE_BYTES / 1024**3:.0f} GiB)",
                "free up space before pulling models",
            )
        )
    return results


def _skipped(name: str, reason: str) -> CheckResult:
    return CheckResult(name, Status.SKIPPED, reason)
