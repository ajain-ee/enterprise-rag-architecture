from __future__ import annotations

import typer

app = typer.Typer(
    name="rag",
    help="Local-first enterprise RAG pipeline.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """Local-first enterprise RAG pipeline."""
