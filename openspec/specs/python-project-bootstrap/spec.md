# python-project-bootstrap Specification

## Purpose
TBD - created by archiving change p0-s1-project-setup. Update Purpose after archive.
## Requirements
### Requirement: Project declares Python package metadata
The project SHALL declare itself as a Python package named `rag` with version `0.1.0`, Python requirement `>=3.12`, and a `uv_build` build system in `pyproject.toml`.

#### Scenario: pyproject.toml is valid
- **WHEN** a developer reads `pyproject.toml`
- **THEN** the `[project]` table contains `name = "rag"`, `version = "0.1.0"`, and `requires-python = ">=3.12"`
- **AND** the `[build-system]` table specifies `uv_build` as the build backend

### Requirement: Package is importable from source layout
The source code SHALL live under `src/rag/` and the package SHALL be importable as `rag` after running `uv sync`.

#### Scenario: Import succeeds
- **WHEN** a developer runs `uv run python -c "import rag"`
- **THEN** the command exits with status 0 and no import errors

### Requirement: Dependencies are locked
The project SHALL include a `uv.lock` file that reflects the current dependency set.

#### Scenario: Lockfile is present and consistent
- **WHEN** a developer runs `uv sync`
- **THEN** the environment synchronizes without requiring dependency resolution

### Requirement: Repository ignores generated and local files
The repository SHALL include a `.gitignore` that excludes Python build artifacts, virtual environments, and local tooling directories.

#### Scenario: git status is clean for generated files
- **WHEN** a developer runs `uv sync` and then `git status --ignored`
- **THEN** `.venv/`, `__pycache__/`, `*.egg-info`, and `.remember/` are ignored

### Requirement: Project documentation is present
The repository SHALL contain a `README.md` describing the project and a `PLAN.md` describing the learning roadmap.

#### Scenario: Documentation files exist
- **WHEN** a developer lists the repository root
- **THEN** both `README.md` and `PLAN.md` are present

