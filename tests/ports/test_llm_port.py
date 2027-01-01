from __future__ import annotations

import ast
from pathlib import Path

import rag.ports

ALLOWED_THIRD_PARTY: set[str] = set()


def test_ports_import_no_provider_library() -> None:
    stdlib = {"__future__", "abc", "collections", "dataclasses", "datetime", "typing", "rag"}
    package_dir = Path(rag.ports.__file__).parent
    for path in package_dir.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            for module in modules:
                top = module.split(".")[0]
                assert top in stdlib | ALLOWED_THIRD_PARTY, f"{path.name} imports {module}"
