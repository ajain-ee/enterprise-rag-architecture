# agent-context-validator Specification

## Purpose
TBD - created by archiving change add-agent-context-and-tooling-docs. Update Purpose after archive.
## Requirements
### Requirement: Validator script checks context file completeness
The project SHALL contain a validator module that checks `CLAUDE.md` and `AGENTS.md` for required sections, placeholder tokens, minimum content length, and cross-file consistency.

#### Scenario: Valid files pass
- **WHEN** a developer runs `uv run validate-agent-context`
- **THEN** the command exits with status 0 and prints a success message

### Requirement: Validator reports specific failures
When `CLAUDE.md` or `AGENTS.md` violates a rule, the validator SHALL print the file, rule, and a actionable message, then exit with a non-zero status.

#### Scenario: Missing section fails with detail
- **WHEN** `CLAUDE.md` is missing the Workflow section
- **THEN** the validator prints a message identifying the missing section in `CLAUDE.md`
- **AND** exits with status 1

### Requirement: Validator is runnable as a project command
The project SHALL expose the validator through `pyproject.toml` so it can be invoked as `uv run validate-agent-context` or an equivalent documented command.

#### Scenario: Command invocation works
- **WHEN** a developer runs the documented validation command
- **THEN** the validator executes without requiring manual path entry

