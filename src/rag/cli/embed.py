from __future__ import annotations

from pathlib import Path

import typer

from rag.adapters.ollama import OllamaEmbedder
from rag.config import ConfigError, load_config
from rag.ports import Embedder, EmbedderError
from rag.telemetry import InstrumentedEmbedder, default_sink


def _build_embedder(config: Path) -> Embedder:
    settings = load_config(config)
    inner = OllamaEmbedder.from_settings(settings)
    return InstrumentedEmbedder(inner, default_sink(), settings.embedder.model)


def embed(
    text: str = typer.Argument(..., help="Text to embed."),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """Embed text with the configured model and print the vector dimension."""
    try:
        result = _build_embedder(config).embed([text])
    except (ConfigError, EmbedderError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    preview = ", ".join(f"{x:.4f}" for x in result.vectors[0][:5])
    typer.echo(f"dimension: {result.dimension}")
    typer.echo(f"model: {result.model}")
    typer.echo(f"latency: {result.latency_ms:.0f} ms")
    typer.echo(f"first 5: [{preview}, ...]")
