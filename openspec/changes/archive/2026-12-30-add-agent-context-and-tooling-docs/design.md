## Context

The project is a learning build for a local-first enterprise RAG pipeline. We have just completed P0.S1 (project setup) and are about to add config loading, CLI, and model ports. At this inflection point, agent contributors (Claude, Cursor, Copilot, Aider, future tools) need reliable context about the project’s goals, constraints, architecture, and workflow. Without written context, agents will hallucinate conventions, re-litigate decisions, and drift from the local-first, provider-port design.

## Goals / Non-Goals

**Goals:**
- Provide a concise but complete project context file optimized for Claude Code / Claude in IDE (`CLAUDE.md`).
- Provide a general agent context file (`AGENTS.md`) that any agent can consume.
- Capture the modern GenAI/RAG tooling landscape in a research doc so the team can reference trends and make deliberate adoption choices.
- Provide an automated validator that fails when context files are incomplete or contain placeholders.
- Make validation runnable locally via `uv run` and eventually in CI.

**Non-Goals:**
- Replacing `README.md` or `PLAN.md`; the new files complement them.
- Enforcing a specific IDE or agent; the files must remain tool-agnostic where possible.
- Adding runtime dependencies to the RAG package; validator dependencies live in a dev/extras group.
- Writing exhaustive tutorials; context files should be reference material, not prose.

## Decisions

- **Two context files instead of one.** `CLAUDE.md` is tuned for Claude’s project-context parsing (concise, imperative, Claude-specific workflow cues). `AGENTS.md` is broader and stable for any agent. This avoids overfitting to one tool while giving Claude richer signals.
- **Markdown with structured sections.** Both files use predictable H2 sections so the validator can parse them without a full markdown AST library. This keeps the validator lightweight.
- **Validator as a Python script, not a pre-commit hook yet.** A script keeps it explicit and testable. We can wire it into pre-commit or CI later without changing the script.
- **Research doc under `docs/`, not in the context files.** The landscape research is valuable background but too long for agent context. It lives in `docs/ai-tooling-landscape.md` and is referenced from `AGENTS.md`.
- **Validation rules start strict but minimal.** Required sections, no placeholder tokens (e.g. `TODO`, `FIXME`, `<name>`), word-count minimums, and cross-file consistency. Rules can expand as the project matures.

## Risks / Trade-offs

- **[Risk]** Context files drift out of date as the project evolves.  
  **Mitigation:** The validator catches stale placeholders; periodic ADR updates keep architecture sections current; the OpenSpec archive step itself documents changes.
- **[Risk]** Overly long context files waste tokens and reduce agent focus.  
  **Mitigation:** Both files are capped in length; detailed reasoning lives in ADRs and the landscape doc, with links from the context files.
- **[Risk]** Multiple context files create conflicting instructions.  
  **Mitigation:** `AGENTS.md` is the source of truth for cross-agent rules; `CLAUDE.md` only adds Claude-specific workflow details and defers to `AGENTS.md` for project fundamentals.
- **[Trade-off]** Strict validation may reject legitimate placeholders during early drafting.  
  **Mitigation:** The validator is a dev tool, not a commit blocker initially; authors can run it locally and choose when to enforce.
