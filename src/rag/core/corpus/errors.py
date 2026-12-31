from __future__ import annotations


class RegistryError(Exception):
    """Any registry failure. The original DuckDB or SQLAlchemy error, if any, is `__cause__`."""
