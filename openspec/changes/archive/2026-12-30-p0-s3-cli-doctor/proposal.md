## Why

Every story in this project ends with a runnable command, but `rag` is still a placeholder that prints "Hello from rag!". P0.S3 turns it into a real Typer CLI with an empty `doctor` command, so P0.S4 (`rag llm`), P0.S5 (`rag embed`) and P0.S6 (`doctor` checks) each add a command to a CLI that already exists.

## What Changes

- Add `typer` as a runtime dependency.
- Add a `rag.cli` package with a Typer app and a `doctor` command that runs, prints a short placeholder message, and exits 0.
- Point the `rag` script entry in `pyproject.toml` at the new app and remove the placeholder `main()` from `rag/__init__.py`.
- Add unit tests that invoke the app through Typer's test runner.

## Capabilities

### New Capabilities

- `cli`: The `rag` command-line entry point and its `doctor` subcommand. `doctor` performs no checks yet.

### Modified Capabilities

- None.

## Impact

- New files: `src/rag/cli/` package, `tests/cli/`.
- Modified files: `pyproject.toml`, `uv.lock`, `src/rag/__init__.py`.
- `uv run rag` changes from printing a greeting to showing Typer help.
- `doctor` does not read `config.yaml` or contact Ollama. That arrives in P0.S6.
