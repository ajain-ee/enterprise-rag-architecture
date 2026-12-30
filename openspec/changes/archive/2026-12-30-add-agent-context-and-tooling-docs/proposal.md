## Why

As the codebase grows and AI agents become regular contributors, the project needs a single, authoritative source of context that agents can read before editing code. Without it, every agent session starts from zero, leading to inconsistent conventions, duplicated decisions, and guesses about stack and workflow. This change captures our architecture, conventions, and tooling choices in agent-readable files and adds a validator so the context stays complete and current.

## What Changes

- Add `CLAUDE.md` — a project-level system context file for Claude Code / Claude-in-IDE with stack, conventions, ADRs, workflow, and quality gates.
- Add `AGENTS.md` — a general agent context file usable by Cursor, Copilot, Aider, or any future agent, covering project goals, boundaries, and contribution rules.
- Add `docs/ai-tooling-landscape.md` — a curated research doc capturing current GenAI/RAG scaffolding, SDLC, local tooling, and productivity patterns.
- Add a validator script under `scripts/validate_agent_context.py` that checks `CLAUDE.md` and `AGENTS.md` for required sections, non-placeholder content, and internal consistency.
- Wire the validator into `pyproject.toml` as a uv script or dev command so it can run in CI later.

## Capabilities

### New Capabilities

- `agent-context-files`: Standard project context files (`CLAUDE.md`, `AGENTS.md`) that describe stack, workflow, boundaries, and quality expectations for AI agents.
- `ai-tooling-landscape-doc`: Living research document that maps the modern GenAI/RAG tooling landscape and explains how our project aligns with it.
- `agent-context-validator`: Automated validation that `CLAUDE.md` and `AGENTS.md` remain complete, consistent, and free of placeholder text.

### Modified Capabilities

- None.

## Impact

- Adds four new files (`CLAUDE.md`, `AGENTS.md`, `docs/ai-tooling-landscape.md`, `scripts/validate_agent_context.py`).
- Adds one dev dependency group or script entry in `pyproject.toml` for the validator.
- No runtime behavior changes; purely developer-experience and documentation.
- Sets the pattern for how future context changes are introduced and validated.
