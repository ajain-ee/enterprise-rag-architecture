## Context

The repository is a personal learning build for a local-first enterprise RAG pipeline. Before adding runtime components (config loader, CLI, model ports, telemetry), the codebase needs a reproducible Python project scaffold. The chosen toolchain is `uv` for environment and dependency management, with a `src/` package layout.

## Goals / Non-Goals

**Goals:**
- Provide a named, importable Python package (`rag`) under `src/rag/`.
- Pin project metadata and dependency state in `pyproject.toml` and `uv.lock`.
- Keep the repository clean with a Python-aware `.gitignore`.
- Ensure `uv sync` and `uv run python -c "import rag"` work on a fresh clone.

**Non-Goals:**
- Adding runtime dependencies or CLI behavior (those belong to P0.S2 onward).
- Changing the content of `PLAN.md` beyond confirming it is present.
- Committing on behalf of the user; the commit remains pending approval per the repo's review-before-commit mode.

## Decisions

- **Tooling: `uv` over `pip`/`poetry`/`pdm`.** The project uses `uv` for fast, reproducible installs and lockfiles. This aligns with the PLAN.md tooling choice and keeps the workflow lightweight.
- **Layout: `src/` package structure.** Placing the package under `src/rag/` avoids accidental imports against the working directory and matches modern Python packaging best practice.
- **Build backend: `uv_build`.** Using `uv_build` as the PEP 517 backend keeps the build consistent with the `uv` toolchain.
- **Python version: `>=3.12`.** Locked to the version declared in `.python-version` for consistency.
- **`.gitignore` scope:** Covers Python artifacts, virtual environments, and the local `.remember/` tooling directory only. Does not include IDE-specific files yet.

## Risks / Trade-offs

- **[Risk]** `uv_build` is still evolving; future `uv` versions may change build backend recommendations.  
  **Mitigation:** Pin the backend version range and update deliberately when `uv` releases a new recommended backend.
- **[Risk]** The `rag` console script points to `rag:main`, which does not exist yet.  
  **Mitigation:** This is intentional scaffolding for P0.S3; the entrypoint will be implemented in a later story.
- **[Trade-off]** Minimal initial `dependencies` list keeps the lockfile empty but means every capability will add a dependency change in its own story.
