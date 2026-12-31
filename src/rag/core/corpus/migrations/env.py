from __future__ import annotations

from alembic import context

# The caller (rag.core.corpus.migrate) passes an open connection; no URL is configured here.
connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=None)
with context.begin_transaction():
    context.run_migrations()
