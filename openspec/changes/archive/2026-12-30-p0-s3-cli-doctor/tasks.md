## 1. Dependencies and entry point

- [x] 1.1 Add `typer` as a runtime dependency with `uv add typer`
- [x] 1.2 Change the `rag` script in `pyproject.toml` to `rag.cli:app` and remove the placeholder `main()` from `src/rag/__init__.py`

## 2. CLI implementation

- [x] 2.1 Create `src/rag/cli/app.py` with the Typer app and an empty `@app.callback()` so `doctor` stays a named subcommand
- [x] 2.2 Create `src/rag/cli/doctor.py` with a `doctor` command that echoes a "no checks implemented yet" message
- [x] 2.3 Create `src/rag/cli/__init__.py` exporting `app` and registering the `doctor` command

## 3. Tests

- [x] 3.1 Add `tests/cli/test_doctor.py` using `CliRunner`: `doctor` exits 0 and prints the placeholder message
- [x] 3.2 Cover `--help` listing `doctor`, and an unknown command exiting non-zero

## 4. Verification

- [x] 4.1 Run `uv run pytest` and confirm all tests pass
- [x] 4.2 Run `uv run rag doctor` and confirm it prints the message and exits 0
- [x] 4.3 Run `uv run validate-agent-context` and confirm it passes
