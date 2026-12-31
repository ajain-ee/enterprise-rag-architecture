## ADDED Requirements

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
