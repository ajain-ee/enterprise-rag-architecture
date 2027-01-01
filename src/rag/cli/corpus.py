from __future__ import annotations

from pathlib import Path

import typer

from rag.adapters.dropfolder import DropFolderConnector
from rag.adapters.object_store_factory import build_object_store
from rag.adapters.pypdfium2 import Pypdfium2PdfParser
from rag.config import ConfigError, load_config
from rag.core.corpus import (
    FetchOutcome,
    ManifestIssue,
    Registry,
    RegistryError,
    check_files,
    ingest,
    load_manifest,
)
from rag.core.corpus.gates import pdf_gates
from rag.ports.object_store import ObjectStoreError
from rag.ports.source_connector import SourceError

corpus_app = typer.Typer(name="corpus", help="Corpus manifest and landing checks.", no_args_is_help=True)
manifest_app = typer.Typer(name="manifest", help="Validate corpus/manifest.csv.", no_args_is_help=True)
corpus_app.add_typer(manifest_app)
registry_app = typer.Typer(name="registry", help="Sync and inspect the DuckDB registry.", no_args_is_help=True)
corpus_app.add_typer(registry_app)

LANDING_DIR = Path("data/landing")


@manifest_app.command("check")
def check(
    manifest: Path = typer.Option(Path("corpus/manifest.csv"), "--manifest", help="Path to the manifest CSV."),
    files: bool = typer.Option(False, "--files", help="Also check each file exists under data/landing/."),
) -> None:
    """Validate the manifest and print every issue with its line, row and field."""
    rows, issues = load_manifest(manifest)
    if files and rows:
        issues.extend(check_files(rows, LANDING_DIR))

    if not issues:
        typer.echo(f"✓ {manifest}: {len(rows)} rows, no issues")
        return

    for issue in issues:
        typer.echo(_render(issue, manifest))
    typer.echo(f"✗ {len(issues)} issue(s) in {manifest}")
    raise typer.Exit(code=1)


def _render(issue: ManifestIssue, manifest: Path) -> str:
    return issue.render(manifest.name)


def _registry_path(registry: Path | None, config: Path) -> Path:
    if registry is not None:
        return registry
    try:
        return load_config(config).registry.path
    except ConfigError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@registry_app.command("sync")
def registry_sync(
    manifest: Path = typer.Option(Path("corpus/manifest.csv"), "--manifest", help="Path to the manifest CSV."),
    registry: Path | None = typer.Option(None, "--registry", help="Registry file (default: from config)."),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """Validate the manifest, then load it into the registry (idempotent, never deletes)."""
    rows, issues = load_manifest(manifest)
    if issues:
        for issue in issues:
            typer.echo(_render(issue, manifest))
        typer.echo(f"✗ {len(issues)} issue(s) in {manifest}; registry not touched")
        raise typer.Exit(code=1)

    path = _registry_path(registry, config)
    try:
        with Registry(path) as reg:
            report = reg.sync_manifest(rows)
    except RegistryError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"✓ {path}: added {report.added}, updated {report.updated}, unchanged {report.unchanged}")
    if report.not_in_manifest:
        typer.echo(f"{len(report.not_in_manifest)} document(s) in the registry are no longer in the manifest")


@registry_app.command("show")
def registry_show(
    registry: Path | None = typer.Option(None, "--registry", help="Registry file (default: from config)."),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """List documents with their latest version."""
    path = _registry_path(registry, config)
    if not path.is_file():
        typer.echo(f"no registry at {path}; run `rag corpus registry sync` first")
        raise typer.Exit(code=1)
    try:
        with Registry(path) as reg:
            lines = []
            for doc in reg.list_documents():
                latest = reg.latest_version(doc.document_id)
                number = str(latest.version_no) if latest else "-"
                digest = latest.sha256[:12] if latest else "-"
                lines.append(f"{doc.document_id}  {doc.manifest_status}  {number}  {digest}")
    except RegistryError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    for line in lines:
        typer.echo(line)


@corpus_app.command("ingest")
def corpus_ingest(
    registry: Path | None = typer.Option(None, "--registry", help="Registry file (default: from config)."),
    landing: Path | None = typer.Option(None, "--landing", help="Landing directory (default: from config)."),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """Store changed files from the landing directory as the next version of their document."""
    try:
        settings = load_config(config)
    except ConfigError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    path = registry if registry is not None else settings.registry.path
    landing_dir = landing if landing is not None else settings.ingest.landing_dir
    if not path.is_file():
        typer.echo(f"no registry at {path}; run `rag corpus registry sync` first")
        raise typer.Exit(code=1)
    try:
        store = build_object_store(settings.store)
        with Registry(path) as reg:
            result = ingest(reg, store, DropFolderConnector(landing_dir), gates=pdf_gates(Pypdfium2PdfParser()))
    except (RegistryError, SourceError, ObjectStoreError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    for item in result.items:
        parts = [item.outcome.value, item.name]
        if item.outcome in (FetchOutcome.STORED, FetchOutcome.UNCHANGED) and item.version_no is not None:
            parts.append(f"v{item.version_no}")
        if item.detail and item.outcome in (FetchOutcome.STORED, FetchOutcome.FAILED, FetchOutcome.QUARANTINED):
            parts.append(item.detail)
        typer.echo("  ".join(parts))
    typer.echo(
        f"stored {result.stored}, unchanged {result.unchanged}, unregistered {result.unregistered}, "
        f"quarantined {result.quarantined}, "
        f"failed {result.failed}; {result.documents_without_file} document(s) with no file"
    )
    if result.failed or result.quarantined:
        raise typer.Exit(code=1)
