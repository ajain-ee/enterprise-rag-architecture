from __future__ import annotations

from rag.cli.app import app
from rag.cli.doctor import doctor

app.command("doctor")(doctor)

__all__ = ["app"]
