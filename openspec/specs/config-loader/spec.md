# config-loader Specification

## Purpose
TBD - created by archiving change p0-s2-config-loader. Update Purpose after archive.
## Requirements
### Requirement: Config file declares Phase 0 settings
The repository SHALL include a `config.yaml` at its root that declares the Ollama base URL, the chat model name, the embedding model name, and the request timeout in seconds.

#### Scenario: Default config file exists
- **WHEN** a developer lists the repository root
- **THEN** `config.yaml` is present and contains `ollama.base_url`, `llm.model`, `embedder.model`, and `ollama.timeout_seconds`

### Requirement: Loader returns typed, validated settings
The system SHALL provide `load_config(path)` in the `rag.config` package that reads a YAML file and returns an immutable settings object with typed fields.

#### Scenario: Valid config loads
- **WHEN** `load_config` is called with a path to a valid config file
- **THEN** it returns a settings object whose `ollama.timeout_seconds` is a number and whose `llm.model` is a string

#### Scenario: Settings are immutable
- **WHEN** code attempts to assign a new value to a loaded settings field
- **THEN** the assignment raises an error and the settings object is unchanged

### Requirement: Invalid config fails at load time with a clear error
The loader SHALL raise `ConfigError` for any invalid config. The error message SHALL include the file path and the name of the offending field.

#### Scenario: Missing field is reported by name
- **WHEN** the config file omits `llm.model`
- **THEN** `load_config` raises `ConfigError` and the message contains `llm.model`

#### Scenario: Wrong type is reported by name
- **WHEN** the config file sets `ollama.timeout_seconds` to the string `"thirty"`
- **THEN** `load_config` raises `ConfigError` and the message contains `ollama.timeout_seconds`

#### Scenario: Out-of-range value is rejected
- **WHEN** the config file sets `ollama.timeout_seconds` to `0` or a negative number
- **THEN** `load_config` raises `ConfigError` and the message contains `ollama.timeout_seconds`

#### Scenario: Malformed base URL is rejected
- **WHEN** the config file sets `ollama.base_url` to a value that is not an http or https URL
- **THEN** `load_config` raises `ConfigError` and the message contains `ollama.base_url`

#### Scenario: Unknown key is rejected
- **WHEN** the config file contains a key not in the schema, such as `llm.modle`
- **THEN** `load_config` raises `ConfigError` and the message contains the unknown key's name

#### Scenario: Missing file is reported with its path
- **WHEN** `load_config` is called with a path that does not exist
- **THEN** it raises `ConfigError` and the message contains that path

#### Scenario: Invalid YAML is reported
- **WHEN** the file is not valid YAML
- **THEN** `load_config` raises `ConfigError` and the message contains the file path

### Requirement: YAML is parsed safely
The loader SHALL parse YAML with a safe loader that does not construct arbitrary Python objects.

#### Scenario: Unsafe YAML tag is rejected
- **WHEN** the file contains a `!!python/object` tag
- **THEN** `load_config` raises `ConfigError` and does not execute the tag

### Requirement: Config selects and validates the object store backend
The settings object SHALL include a `store` section with `backend` set to `localfs` or `s3`, a `localfs` block with `root`, and an `s3` block with `bucket`, optional `endpoint_url` and optional `region`. When `store` is omitted the loader SHALL default to `backend: localfs` with `root: data/store`. Credentials SHALL NOT be part of the schema.

#### Scenario: Store section omitted
- **WHEN** a config file has no `store` section
- **THEN** `load_config` succeeds and `store.backend` is `localfs` with root `data/store`

#### Scenario: S3 backend without bucket is rejected
- **WHEN** the config sets `store.backend` to `s3` and omits `store.s3.bucket`, or sets it to an empty string
- **THEN** `load_config` raises `ConfigError` and the message contains `store.s3.bucket`

#### Scenario: Unknown backend is rejected
- **WHEN** the config sets `store.backend` to `gcs`
- **THEN** `load_config` raises `ConfigError` and the message contains `store.backend`

#### Scenario: Malformed endpoint URL is rejected
- **WHEN** the config sets `store.s3.endpoint_url` to a value that is not an http or https URL
- **THEN** `load_config` raises `ConfigError` and the message contains `store.s3.endpoint_url`

#### Scenario: Unknown store key is rejected
- **WHEN** the config contains `store.s3.access_key`
- **THEN** `load_config` raises `ConfigError` and the message contains `access_key`

### Requirement: Config selects the registry file
The settings object SHALL include a `registry` section with a `path` to the DuckDB registry file. When `registry` is omitted the loader SHALL default to `data/registry.duckdb`. The section SHALL reject unknown keys.

#### Scenario: Registry section omitted
- **WHEN** a config file has no `registry` section
- **THEN** `load_config` succeeds and `registry.path` is `data/registry.duckdb`

#### Scenario: Custom path
- **WHEN** the config sets `registry.path` to `var/reg.duckdb`
- **THEN** `registry.path` equals `Path("var/reg.duckdb")`

#### Scenario: Unknown registry key is rejected
- **WHEN** the config contains `registry.url`
- **THEN** `load_config` raises `ConfigError` and the message contains `url`

#### Scenario: Empty path is rejected
- **WHEN** the config sets `registry.path` to an empty string
- **THEN** `load_config` raises `ConfigError` and the message contains `registry.path`

### Requirement: Config selects the landing directory
The settings object SHALL include an `ingest` section with a `landing_dir` path for the drop folder. When `ingest` is omitted the loader SHALL default to `data/landing`. The section SHALL reject unknown keys and an empty `landing_dir`.

#### Scenario: Ingest section omitted
- **WHEN** a config file has no `ingest` section
- **THEN** `load_config` succeeds and `ingest.landing_dir` is `data/landing`

#### Scenario: Custom landing directory
- **WHEN** the config sets `ingest.landing_dir` to `var/inbox`
- **THEN** `ingest.landing_dir` equals `Path("var/inbox")`

#### Scenario: Unknown ingest key is rejected
- **WHEN** the config contains `ingest.pattern`
- **THEN** `load_config` raises `ConfigError` and the message contains `pattern`

#### Scenario: Empty landing directory is rejected
- **WHEN** the config sets `ingest.landing_dir` to an empty string
- **THEN** `load_config` raises `ConfigError` and the message contains `ingest.landing_dir`

