## Context

`AGENTS.md` fixes Typer as the CLI framework, and every later Phase 0 story adds a subcommand. The CLI therefore needs a stable shape before `doctor` has any real behavior. `pyproject.toml` currently maps `rag` to `rag:main`, a placeholder in `__init__.py`.

## Goals / Non-Goals

**Goals:**
- `uv run rag doctor` runs and exits 0.
- A single Typer app that later stories extend by registering commands.
- The CLI layer stays thin: commands call into `core/` or adapters, and hold no business logic.

**Non-Goals:**
- Any doctor check (Ollama, models, disk, config). That is P0.S6.
- Reading `config.yaml` or choosing a default config path.
- Rich or colored output. P0.S6 decides how red/green status renders.
- Logging setup or telemetry (P0.S7).

## Decisions

- **Typer app in `rag/cli/__init__.py`, one module per command group.** `doctor` lives in `rag/cli/doctor.py` and is registered on the app in `rag/cli/app.py`. Alternative: put everything in one file. Rejected because P0.S4 to P0.S6 each add commands and one file would grow quickly.
- **Entry point `rag = "rag.cli:app"`.** Typer apps are callable, so the script target is the app itself. The placeholder `main()` in `rag/__init__.py` is removed so there is one entry point.
- **Commands registered explicitly with `app.command("doctor")`, not a multi-command single-callback hack.** Typer collapses an app with one command into a bare command, so `rag doctor` would fail. A `@app.callback()` with no behavior keeps `doctor` as a named subcommand while only one command exists.
- **Output through `typer.echo`.** The CLI layer is the place for user-facing output; the no-`print` rule applies to library code.
- **Tests use `typer.testing.CliRunner`.** No subprocess, so tests stay fast.

## Risks / Trade-offs

- **[Risk]** Forgetting the callback makes `rag doctor` an unknown command until a second command exists. **Mitigation:** a test invokes `["doctor"]` explicitly.
- **[Trade-off]** A placeholder `doctor` that says nothing useful. It is deliberate: the story's done-when is only that the command runs.

## Open Questions

- None.
