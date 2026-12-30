from __future__ import annotations

from rag.cli.app import app
from rag.cli.doctor import doctor
from rag.cli.llm import llm

app.command("doctor")(doctor)
app.command("llm")(llm)

__all__ = ["app"]
