## 1. Research and landscape doc

- [x] 1.1 Create `docs/ai-tooling-landscape.md` with scaffolding, SDLC, local RAG tooling, productivity patterns, and project-alignment sections
- [x] 1.2 Ensure the doc includes concrete tools, a table of contents, and maps project choices to trends

## 2. Agent context files

- [x] 2.1 Create `AGENTS.md` with project goal, boundaries, file layout, ADR references, and contribution rules
- [x] 2.2 Create `CLAUDE.md` with purpose, tech stack, architecture, conventions, workflow, testing, and quality gates
- [x] 2.3 Cross-reference `README.md`, `PLAN.md`, and `docs/adr/` in both context files
- [x] 2.4 Ensure no placeholder tokens (TODO, FIXME, `<name>`, etc.) remain in either file

## 3. Validator

- [x] 3.1 Create `src/rag/_dev/validate_agent_context.py` with checks for required sections, placeholders, minimum length, and cross-file consistency
- [x] 3.2 Wire the validator into `pyproject.toml` as a runnable command (`uv run validate-agent-context`)
- [x] 3.3 Run the validator and confirm all context files pass

## 4. Verification

- [x] 4.1 Run `uv run validate-agent-context` and fix any failures
- [x] 4.2 Verify `uv run python -c "import rag"` still works
