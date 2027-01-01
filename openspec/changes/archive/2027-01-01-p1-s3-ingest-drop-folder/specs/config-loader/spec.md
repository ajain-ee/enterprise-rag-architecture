## ADDED Requirements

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
