# agent-context-files Specification

## Purpose
TBD - created by archiving change add-agent-context-and-tooling-docs. Update Purpose after archive.
## Requirements
### Requirement: CLAUDE.md exists and covers project fundamentals
The project SHALL contain a `CLAUDE.md` file at the repository root that includes sections for project purpose, tech stack, architecture, coding conventions, workflow, testing, and quality gates.

#### Scenario: Required sections are present
- **WHEN** a developer reads `CLAUDE.md`
- **THEN** it contains H2 sections for Purpose, Tech Stack, Architecture, Conventions, Workflow, Testing, and Quality Gates
- **AND** every section contains non-placeholder content

### Requirement: AGENTS.md exists and is tool-agnostic
The project SHALL contain an `AGENTS.md` file at the repository root that describes the project for any AI agent, including goals, boundaries, file layout, decision records, and contribution rules.

#### Scenario: Agent context is complete
- **WHEN** an agent reads `AGENTS.md` before editing code
- **THEN** it can identify the project goal, primary language, package layout, where ADRs live, and the rules for proposing changes

### Requirement: Context files avoid stale placeholders
Neither `CLAUDE.md` nor `AGENTS.md` SHALL contain placeholder tokens such as `TODO`, `FIXME`, `<name>`, `<path>`, or empty bullet lists used as filler.

#### Scenario: Placeholder-free content
- **WHEN** the validator scans both context files
- **THEN** no placeholder tokens are found

### Requirement: Context files cross-reference canonical project documents
Both context files SHALL reference `README.md`, `PLAN.md`, and `docs/adr/` so agents know where deeper context lives.

#### Scenario: References are present
- **WHEN** a developer searches for references in `CLAUDE.md` and `AGENTS.md`
- **THEN** each file mentions `README.md`, `PLAN.md`, and the ADR directory

