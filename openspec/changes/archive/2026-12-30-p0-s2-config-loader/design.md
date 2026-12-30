## Context

Phase 0 is about making every model sit behind a port and swappable through config. Nothing reads config yet, so this story sets the shape and the validation rules that later stories rely on. The project uses Pydantic for typed data and `AGENTS.md` lists Pydantic Settings for config. The first config is a plain YAML file with no environment overrides, so this story starts with Pydantic models and a YAML reader.

## Goals / Non-Goals

**Goals:**
- One `config.yaml` at the repo root that describes the Phase 0 settings.
- `load_config(path)` returns a typed, immutable settings object.
- Every validation failure names the field and the reason, and does not produce a Python traceback as the only output.

**Non-Goals:**
- Environment variable overrides, `.env` files, or secrets. Nothing secret exists yet.
- Calling Ollama or checking that a model is pulled (P0.S6).
- A CLI command that reads the config (P0.S3).
- Config for Qdrant, chunking, retrieval, or telemetry. Each arrives with its own story.

## Decisions

- **Pydantic models with `extra="forbid"`.** A typo such as `modle:` fails with "unknown field" instead of being silently ignored. Alternative: accept unknown keys. Rejected because silent typos are the failure this story exists to prevent.
- **Plain Pydantic `BaseModel` over `pydantic-settings`.** `pydantic-settings` shines for environment-variable merging, which we don't need yet. Alternative: adopt `pydantic-settings` now. Rejected for now to keep the first loader small; revisit when P0.S3 or later needs env overrides, which would be a deliberate change to this capability.
- **`yaml.safe_load`.** Never `yaml.load`, which can execute arbitrary constructors from a file.
- **Settings are frozen (`frozen=True`).** Later code cannot mutate config mid-run, which keeps telemetry snapshots accurate.
- **`load_config(path: Path)` takes an explicit path.** No hidden search for a config file. The CLI in P0.S3 chooses the default path.
- **Errors wrapped in `ConfigError`.** Callers catch one exception type. The message includes the file path, and for validation errors, the field location and message from Pydantic.

## Risks / Trade-offs

- **[Risk]** A future story needs env overrides and this loader must change shape. **Mitigation:** the public function is `load_config(path)`, so the internals can switch to `pydantic-settings` without changing callers.
- **[Risk]** Model names in `config.yaml` are not checked against what Ollama has installed. **Mitigation:** deferred to P0.S6 `doctor`, which is the story designed for that check.
- **[Trade-off]** Required fields with no defaults make the config file more verbose, but a missing value fails at load time instead of silently falling back to a value we did not choose.

## Open Questions

- The default chat model in `config.yaml` is a placeholder (`llama3.1:8b`). Confirm which model you want to pull on the M2 Pro before P0.S4.
