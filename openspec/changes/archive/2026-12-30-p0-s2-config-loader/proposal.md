## Why

Every later story reads settings: model names, the Ollama URL, and eventually Qdrant paths and chunk sizes. Without a single config file and a typed loader, those values end up hardcoded or read as untyped dictionaries, and a typo only fails mid-run. P0.S2 adds one `config.yaml` and a loader that rejects bad config at load time, so the rest of Phase 0 can depend on it.

## What Changes

- Add `config.yaml` at the repository root with the settings Phase 0 needs: the Ollama base URL, the chat model name, the embedding model name, and the request timeout.
- Add a `rag.config` module with Pydantic models that describe the config shape and a `load_config(path)` function that returns the validated settings.
- Reject unknown keys, missing fields, wrong types, and out-of-range values with an error that names the offending field.
- Add `pyyaml` and `pydantic` as runtime dependencies and `pytest` as a dev dependency.
- Add unit tests for the valid file and for each class of invalid file.

## Capabilities

### New Capabilities

- `config-loader`: A `config.yaml` file and a typed loader that validates it at load time and raises a clear error for invalid settings.

### Modified Capabilities

- None.

## Impact

- New files: `config.yaml`, `src/rag/config/` package, `tests/config/`.
- Modified files: `pyproject.toml` and `uv.lock` (new dependencies).
- No CLI behavior changes. The `rag` command is still a placeholder until P0.S3 reads the config.
- Later stories (P0.S4 onward) import `load_config` to get model names and URLs instead of hardcoding them.
