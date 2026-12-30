# ADR-0002: Python tooling & project layout

- Status: Accepted
- Phase: 0 — Lab Foundations
- Date: 2026-12-28 (filled in 2026-12-30)
- Changes: `p0-s1-project-setup`, `p0-s2-config-loader`, `p0-s3-cli-doctor`

## Context
About 85 stories, each of which must be runnable and reproducible on any machine. Bad configuration must fail when loaded, not halfway through a slow model call.

## Decision
- **`uv` with a lockfile** for the environment (`uv sync`, `uv run`, `uv add`), with `uv_build` as the build backend. Python 3.12+.
- **`src/rag/` layout**, always imported as `rag.xxx`. Modules: `cli/`, `config/`, `ports/`, `adapters/`, `core/`, `telemetry/`.
- **Typer CLI**, one `rag <command>` per story. The CLI layer stays thin: commands call `core/` or adapters. Commands that need config read `config.yaml` from the current directory, with `--config` to override.
- **Typed `config.yaml`.** `load_config(path)` validates into frozen Pydantic `BaseModel`s with `extra="forbid"`, parsed with `yaml.safe_load`. Every failure is one `ConfigError` naming the file and the field. We use plain `BaseModel`, not the `pydantic-settings` package, because nothing needs environment overrides yet.
- **`rag doctor`** is the environment check. Its logic is in `core/doctor.py` with injected I/O, and the CLI only renders. It checks config, Ollama, both models and disk, skips checks that depend on a failed one, and exits 1 if any check fails. Model names follow Ollama's tagging (`bge-m3` matches `bge-m3:latest`).
- **pytest** for tests, with external services faked.

## Alternatives considered
- **pip + venv, or poetry.** Slower and no single lockfile workflow. `uv` also manages the Python version.
- **Flat layout.** Allows accidentally importing from the repo root instead of the installed package.
- **argparse, or notebooks instead of a CLI.** Neither gives one runnable, testable command per story.
- **`pydantic-settings` now.** Deferred, not rejected: it merges env vars and `.env` files, which nothing needs yet. `load_config(path)` is the only entry point, so its internals can change without touching callers.
- **Raw dicts or dataclasses for config.** Silent typos and hand-written validation.
- **Doctor logic inside the Typer command.** Untestable without the CLI.

## Consequences
- Easier: reproducible installs, one command per story, and typos such as `modle:` fail at load with the field name. Frozen settings cannot change mid-run, which keeps future run snapshots accurate.
- Harder: required fields make `config.yaml` verbose, and each new setting needs a model change and a test.
- `AGENTS.md` names "Pydantic Settings". Using plain `BaseModel` is a deliberate deviation, revisited when env overrides or secrets arrive (for example a cloud provider key).
- `doctor` does not catch a model that is installed but cannot load (for example, not enough memory). Qdrant will be added to it in Phase 2.
- The disk check uses the home directory with a 5 GiB floor held as a code constant, not config.

## Evidence to accept
- Fresh clone: `uv sync && uv run rag doctor` worked first try, with exit 0 (checked 2026-12-30).
- 83 tests pass, including config tests for missing field, wrong type, bad range, bad URL, unknown key, missing file, bad YAML, an unsafe YAML tag, and immutability.
- `rag doctor` checked live in four states (healthy, missing model, Ollama down, invalid config) with the expected output and exit codes.
