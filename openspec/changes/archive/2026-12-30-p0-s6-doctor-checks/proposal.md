## Why

`rag doctor` runs but checks nothing. The Phase 0 deliverable is "`rag doctor` prints a green or red status for each component". P0.S6 makes it check the config, Ollama, the two configured models, and free disk space, and show the exact fix when something is missing, so a broken setup is diagnosed in one command instead of by a failing `rag llm`.

## What Changes

- Add a `ModelCatalog` port with `list_models()` and a `CatalogError`, and an `OllamaModelCatalog` adapter that reads Ollama's `/api/tags`.
- Add `rag.core.doctor` with `run_checks`, returning one result per check: status (ok, fail, skipped), a detail line, and a fix hint.
- Checks: config loads, Ollama is reachable, the configured chat model is pulled, the configured embedding model is pulled, and enough disk is free.
- `rag doctor` prints one green or red line per check, with the fix on a following line for failures, accepts `--config`, and exits 1 if any check fails.
- A `get_json` helper joins `post_json` in the Ollama HTTP module.

## Capabilities

### New Capabilities

- `doctor`: the checks, their results, and the model-name matching rule.

### Modified Capabilities

- `cli`: the `doctor` requirement changes from "performs no checks" to running the checks above.

## Impact

- New files: `src/rag/ports/catalog.py`, `src/rag/adapters/ollama/catalog.py`, `src/rag/core/` package with `doctor.py`, tests.
- Modified files: `src/rag/adapters/ollama/_http.py`, `src/rag/adapters/ollama/__init__.py`, `src/rag/ports/__init__.py`, `src/rag/cli/doctor.py`.
- No new dependencies and no config changes.
- Out of scope: Qdrant checks (added with the vector store in Phase 2), and test-calling the models.
