from __future__ import annotations

import shutil
from pathlib import Path

import typer

from rag.adapters.ollama import OllamaModelCatalog
from rag.core.doctor import CheckResult, Status, run_checks

_MARKS = {
    Status.OK: ("✓", typer.colors.GREEN),
    Status.FAIL: ("✗", typer.colors.RED),
    Status.SKIPPED: ("-", None),
}


def _free_disk_bytes() -> int:
    return shutil.disk_usage(Path.home()).free


def _render(result: CheckResult) -> str:
    mark, color = _MARKS[result.status]
    line = typer.style(f"{mark} {result.name}", fg=color, dim=color is None)
    return f"{line}: {result.detail}"


def doctor(
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """Check config, Ollama, models and disk, and show the fix for anything red."""
    results = run_checks(
        config,
        catalog_factory=OllamaModelCatalog.from_settings,
        free_disk_bytes=_free_disk_bytes,
    )
    for result in results:
        typer.echo(_render(result))
        if result.status is Status.FAIL and result.fix:
            typer.echo(f"    fix: {result.fix}")

    if any(r.status is Status.FAIL for r in results):
        raise typer.Exit(code=1)
