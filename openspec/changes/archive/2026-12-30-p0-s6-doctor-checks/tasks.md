## 1. Catalog port and adapter

- [x] 1.1 Create `src/rag/ports/catalog.py` with `ModelCatalog` ABC and `CatalogError`; export from `rag.ports`
- [x] 1.2 Add `get_json` to `src/rag/adapters/ollama/_http.py`, sharing error mapping with `post_json`
- [x] 1.3 Create `src/rag/adapters/ollama/catalog.py` with `OllamaModelCatalog` reading `/api/tags`, plus `from_settings`

## 2. Doctor core

- [x] 2.1 Create `src/rag/core/` with `doctor.py`: `Status`, `CheckResult`, `run_checks`, and the model-name matching rule
- [x] 2.2 Implement config, Ollama, chat model, embedding model, and disk checks with the skip rules

## 3. CLI

- [x] 3.1 Update `src/rag/cli/doctor.py`: `--config`, render results in green, red, or dim with fix lines, exit 1 on any fail

## 4. Tests

- [x] 4.1 Core tests with fakes: all ok, invalid config, Ollama down, missing chat model, missing embedding model, tag matching, low disk
- [x] 4.2 Catalog adapter tests with `httpx.MockTransport`
- [x] 4.3 CLI tests: all ok exit 0, missing model exit 1 with the fix line shown

## 5. Verification

- [x] 5.1 Run `uv run pytest` and confirm all tests pass
- [x] 5.2 Run `uv run rag doctor` against local Ollama and confirm all green
- [x] 5.3 Run with a temp config naming a missing model and confirm red with `ollama pull` and exit 1
- [x] 5.4 Run with a wrong Ollama port and confirm red with the fix and skipped model checks
- [x] 5.5 Run `uv run validate-agent-context` and confirm it passes
