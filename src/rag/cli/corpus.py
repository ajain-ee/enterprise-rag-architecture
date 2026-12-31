from __future__ import annotations

from pathlib import Path

import typer

from rag.core.corpus import ManifestIssue, check_files, load_manifest

corpus_app = typer.Typer(name="corpus", help="Corpus manifest and landing checks.", no_args_is_help=True)
manifest_app = typer.Typer(name="manifest", help="Validate corpus/manifest.csv.", no_args_is_help=True)
corpus_app.add_typer(manifest_app)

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
