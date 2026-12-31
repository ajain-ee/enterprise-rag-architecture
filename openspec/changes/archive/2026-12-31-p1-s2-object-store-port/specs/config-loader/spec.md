## ADDED Requirements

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
