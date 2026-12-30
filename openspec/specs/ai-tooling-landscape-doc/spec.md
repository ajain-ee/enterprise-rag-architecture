# ai-tooling-landscape-doc Specification

## Purpose
TBD - created by archiving change add-agent-context-and-tooling-docs. Update Purpose after archive.
## Requirements
### Requirement: Research document captures the GenAI tooling landscape
The project SHALL contain a `docs/ai-tooling-landscape.md` document that maps modern scaffolding, AI-assisted SDLC, local RAG tooling, and productivity patterns relevant to the project.

#### Scenario: Document exists and is structured
- **WHEN** a developer opens `docs/ai-tooling-landscape.md`
- **THEN** it contains H2 sections for Scaffolding, AI-Assisted SDLC, Local-First RAG Tooling, Productivity Patterns, and Project Alignment
- **AND** each section lists concrete tools or patterns, not only generic advice

### Requirement: Landscape document links current choices to industry trends
The document SHALL explicitly connect the project’s current or planned choices (e.g. uv, Ollama, Qdrant, OpenSpec, provider ports) to the trends they represent.

#### Scenario: Alignment is clear
- **WHEN** a developer reads the Project Alignment section
- **THEN** every major project choice maps to a named industry trend or tool category

### Requirement: Landscape document is readable by agents and humans
The document SHALL use Markdown, include a table of contents, and avoid unexplained jargon so it serves as onboarding material.

#### Scenario: New contributor can navigate the doc
- **WHEN** a new developer opens the document
- **THEN** a table of contents is visible within the first 20 lines
- **AND** acronyms are defined on first use

