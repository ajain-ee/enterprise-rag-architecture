from __future__ import annotations

from rag.cli.app import app
from rag.cli.corpus import corpus_app
from rag.cli.doctor import doctor
from rag.cli.embed import embed
from rag.cli.llm import llm

app.command("doctor")(doctor)
app.command("llm")(llm)
app.command("embed")(embed)
app.add_typer(corpus_app)

__all__ = ["app"]
