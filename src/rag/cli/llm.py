from __future__ import annotations

from pathlib import Path

import typer

from rag.adapters.ollama import OllamaLLMClient
from rag.config import ConfigError, load_config
from rag.ports import LLMClient, LLMError
from rag.telemetry import InstrumentedLLMClient, default_sink


def _build_client(config: Path) -> LLMClient:
    settings = load_config(config)
    inner = OllamaLLMClient.from_settings(settings)
    return InstrumentedLLMClient(inner, default_sink(), settings.llm.model)


def llm(
    prompt: str = typer.Argument(..., help="Prompt to send to the local model."),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config file."),
) -> None:
    """Send a prompt to the configured LLM and print the answer with latency."""
    try:
        result = _build_client(config).generate(prompt)
    except (ConfigError, LLMError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(result.text.strip())
    typer.echo(f"\n[{result.model}] latency: {result.latency_ms:.0f} ms", err=False)
