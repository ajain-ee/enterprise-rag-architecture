## 1. Dependencies and config file

- [x] 1.1 Add runtime dependencies `pydantic` and `pyyaml` with `uv add`
- [x] 1.2 Add `pytest` as a dev dependency with `uv add --dev pytest`
- [x] 1.3 Create `config.yaml` at the repo root with `ollama.base_url`, `ollama.timeout_seconds`, `llm.model`, and `embedder.model`

## 2. Loader implementation

- [x] 2.1 Create `src/rag/config/__init__.py` exporting `load_config`, `ConfigError`, and the settings models
- [x] 2.2 Define frozen Pydantic models with `extra="forbid"` for `ollama`, `llm`, and `embedder` sections, with `timeout_seconds` greater than zero and `base_url` restricted to http or https
- [x] 2.3 Implement `load_config(path: Path)` using `yaml.safe_load` and wrap file, YAML, and validation errors in `ConfigError` with the path and field name

## 3. Tests

- [x] 3.1 Add `tests/config/test_loader.py` covering a valid file loads and returns typed values
- [x] 3.2 Cover missing field, wrong type, out-of-range timeout, malformed URL, and unknown key, asserting the field name appears in the error
- [x] 3.3 Cover missing file, invalid YAML, and an unsafe `!!python/object` tag
- [x] 3.4 Cover that assigning to a loaded settings field raises an error

## 4. Verification

- [x] 4.1 Run `uv run pytest` and confirm all tests pass
- [x] 4.2 Run `uv run python -c "from rag.config import load_config; print(load_config('config.yaml'))"` and confirm it prints the settings
- [x] 4.3 Run `uv run validate-agent-context` and confirm it passes
