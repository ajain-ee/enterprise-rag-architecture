## Context

S4 and S5 gave us config, Ollama HTTP access, and the pattern for ports. `doctor` is the first place that must report on several independent things, and keep going after one fails. It must also work when config itself is broken.

## Goals / Non-Goals

**Goals:**
- A failed model check shows red with a copy-pasteable fix (`ollama pull <model>`).
- One failing check does not hide the others, except where a check truly depends on another.
- Check logic is testable without Ollama or a real disk.

**Non-Goals:**
- Qdrant or any Phase 2 component.
- Loading models or calling generation to prove they work.
- Machine-readable output or a `--json` flag.

## Decisions

- **Check logic in `rag/core/doctor.py`, I/O injected.** `run_checks(config_path, *, catalog_factory, free_disk_bytes)` takes a function that builds a `ModelCatalog` from settings and a function that returns free bytes. Tests pass fakes. The CLI passes the Ollama adapter and `shutil.disk_usage`. Alternative: checks inside the Typer command. Rejected because it can't be unit tested without the CLI and violates the thin-CLI rule.
- **A `ModelCatalog` port, not a direct adapter import.** Listing installed models is provider-specific (Ollama's `/api/tags`), so it sits behind a port with `CatalogError`, matching ADR 0001.
- **Dependent checks are skipped, not failed.** If config is invalid, the Ollama and model checks report `skipped` with "needs a valid config", because the real problem is already shown. If Ollama is unreachable, the two model checks are skipped for the same reason. Disk is independent and always runs.
- **Model name matching.** Ollama lists `bge-m3:latest`, while config says `bge-m3`. A configured name with no tag matches `<name>:latest`; a name with a tag must match exactly. Otherwise a correct setup would show red.
- **Disk check on the home directory, where Ollama stores models (`~/.ollama`), fails below 5 GiB.** The threshold is a module constant, not config. Alternative: a config field. Deferred until a second consumer needs it.
- **Result type is a frozen dataclass `CheckResult(name, status, detail, fix)`** with `status` a `StrEnum`. The CLI renders it, and the core never prints.
- **Rendering:** `✓` green for ok, `✗` red for fail, `-` dim for skipped, using `typer.style`. Exit code 1 if any check failed, 0 otherwise. Skipped alone does not fail, since it only occurs behind a failure.

## Risks / Trade-offs

- **[Risk]** A model listed by Ollama may still fail to load (not enough memory). **Mitigation:** out of scope; `rag llm` shows that error.
- **[Trade-off]** The 5 GiB disk threshold is arbitrary; it is a floor for pulling one more small model, not a capacity plan.

## Open Questions

- None.
