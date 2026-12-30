# doctor Specification

## Purpose
TBD - created by archiving change p0-s6-doctor-checks. Update Purpose after archive.
## Requirements
### Requirement: Doctor reports one result per check
The system SHALL provide `run_checks` in `rag.core.doctor`, returning a `CheckResult` for each of these checks, in order: config, Ollama reachable, chat model available, embedding model available, free disk space. Each result SHALL have a name, a status of ok, fail, or skipped, a detail message, and an optional fix hint.

#### Scenario: Everything healthy
- **WHEN** the config is valid, Ollama is reachable, both configured models are installed, and disk space is sufficient
- **THEN** all five results have status ok

#### Scenario: Invalid config
- **WHEN** the config file is missing or invalid
- **THEN** the config check fails with the `ConfigError` message, the Ollama and model checks are skipped, and the disk check still runs

#### Scenario: Ollama unreachable
- **WHEN** the model catalog raises `CatalogError`
- **THEN** the Ollama check fails with a fix mentioning `ollama serve`, and both model checks are skipped

#### Scenario: Missing model shows the fix
- **WHEN** a configured model is not in the installed list
- **THEN** its check fails and its fix is `ollama pull <model>`

#### Scenario: Low disk space
- **WHEN** free disk space is below 5 GiB
- **THEN** the disk check fails with the free amount in its detail

### Requirement: Model names match Ollama's tagging
A configured model name without a tag SHALL match the installed model with the `latest` tag. A configured name with a tag SHALL match only that exact tag.

#### Scenario: Untagged name matches latest
- **WHEN** the config names `bge-m3` and Ollama lists `bge-m3:latest`
- **THEN** the embedding model check is ok

#### Scenario: Tag must match exactly
- **WHEN** the config names `qwen3.5:4b` and Ollama lists only `qwen3.5:8b`
- **THEN** the chat model check fails

### Requirement: Ollama adapter lists installed models
The system SHALL provide a `ModelCatalog` port and an `OllamaModelCatalog` adapter that returns the installed model names from `/api/tags`, raising `CatalogError` for connection failures, timeouts, non-success statuses, and malformed responses.

#### Scenario: Models listed
- **WHEN** Ollama returns a `models` array with `name` fields
- **THEN** `list_models` returns those names

#### Scenario: Connection refused
- **WHEN** the connection to the base URL is refused
- **THEN** `list_models` raises `CatalogError` containing the base URL

