## Why

Before building the local-enterprise RAG pipeline, we need a reproducible Python project scaffold with dependency locking, source layout, and version control. This change establishes that foundation so subsequent phases can depend on a clean, portable, and locally-runnable package.

## What Changes

- Initialize a Python package named `rag` using `uv` and the `src/` layout.
- Add `pyproject.toml` with project metadata, Python version requirement (`3.12`), and build system configuration.
- Add `uv.lock` to lock the initial (empty) dependency set.
- Create `src/rag/__init__.py` so the package is importable.
- Update `.gitignore` for Python/uv artifacts.
- Verify `README.md` and `PLAN.md` are present and consistent with the project roadmap.

## Capabilities

### New Capabilities

- `python-project-bootstrap`: Standard Python project layout, uv-based dependency management, and source package structure for the RAG codebase.

### Modified Capabilities

- None.

## Impact

- Affects repository root files (`pyproject.toml`, `uv.lock`, `.gitignore`, `README.md`, `PLAN.md`) and the new `src/rag/` directory.
- No runtime API or behavioral changes; this is a foundational repository setup change.
- Enables future phases to add dependencies, CLI entrypoints, and modules inside a managed package.
