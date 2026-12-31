# object-store Specification

## Purpose
TBD - created by archiving change p1-s2-object-store-port. Update Purpose after archive.
## Requirements
### Requirement: ObjectStore port is key-based and provider-agnostic
The system SHALL provide an `ObjectStore` abstract class in `rag.ports` with `put(key, data)`, `get(key)`, `exists(key)`, `list(prefix)` and `delete(key)`. `data` and `get` results SHALL be `bytes`, keys SHALL be `str`, and no method signature or return value SHALL contain a provider-specific type.

#### Scenario: Round trip
- **WHEN** `put("raw/a.pdf", b"hello")` is called and then `get("raw/a.pdf")`
- **THEN** `get` returns exactly `b"hello"`

#### Scenario: Empty object
- **WHEN** `put("raw/empty", b"")` is called and then `get("raw/empty")`
- **THEN** `get` returns `b""` and `exists("raw/empty")` is true

#### Scenario: Unicode and spaces in keys
- **WHEN** an object is stored under `raw/résumé 1.txt`
- **THEN** `get` returns its bytes and `list("raw/")` includes that exact key

### Requirement: Missing keys raise ObjectNotFound
`get` on a key that does not exist SHALL raise `ObjectNotFound`, a subclass of `ObjectStoreError`. `exists` SHALL return a boolean for a missing key and SHALL NOT raise.

#### Scenario: Get a missing key
- **WHEN** `get("raw/nope.pdf")` is called on an empty store
- **THEN** `ObjectNotFound` is raised
- **AND** no `FileNotFoundError` or botocore exception type escapes

#### Scenario: Exists reflects state
- **WHEN** a key is written, checked, deleted and checked again
- **THEN** `exists` returns true after the write and false after the delete, and false for a key never written

### Requirement: Provider errors keep their cause
Every error raised by an adapter SHALL derive from `ObjectStoreError` and SHALL carry the original provider exception as `__cause__`. A provider failure that is not a recognised category (for example a missing bucket, access denied, throttling, a timeout or an unreachable endpoint) SHALL be wrapped in `ObjectStoreError` and SHALL NOT be swallowed, retried silently or reclassified as `ObjectNotFound`.

#### Scenario: Mapped error preserves cause
- **WHEN** `get` raises `ObjectNotFound` for a missing key
- **THEN** `__cause__` is the underlying provider exception (`FileNotFoundError` locally, the botocore `ClientError` for S3)

#### Scenario: Unmapped provider failure is wrapped
- **WHEN** the S3 adapter is configured with a bucket that does not exist and `put` is called
- **THEN** `ObjectStoreError` is raised, it is not `ObjectNotFound`, and `__cause__` is the botocore `ClientError` whose error code is `NoSuchBucket`

### Requirement: Put overwrites
`put` on an existing key SHALL replace the stored bytes without error.

#### Scenario: Overwrite
- **WHEN** `put("raw/a", b"one")` is followed by `put("raw/a", b"two")`
- **THEN** `get("raw/a")` returns `b"two"`

### Requirement: Delete is idempotent
`delete` on a key that does not exist SHALL succeed without raising.

#### Scenario: Delete a missing key
- **WHEN** `delete("raw/never-written")` is called
- **THEN** no error is raised

#### Scenario: Delete removes the object
- **WHEN** an existing key is deleted
- **THEN** `exists` is false and `get` raises `ObjectNotFound`

### Requirement: List is a sorted string-prefix match
`list(prefix)` SHALL return every stored key that starts with `prefix` as a plain string comparison, as a `list[str]` sorted lexicographically. The prefix SHALL NOT be interpreted as a directory.

#### Scenario: Prefix filter
- **WHEN** keys `raw/a`, `raw/b` and `quarantine/c` are stored and `list("raw/")` is called
- **THEN** the result is `["raw/a", "raw/b"]`

#### Scenario: Partial-name prefix
- **WHEN** keys `raw/abc` and `raw/abd` and `raw/xyz` are stored and `list("raw/ab")` is called
- **THEN** the result is `["raw/abc", "raw/abd"]`

#### Scenario: Sorted regardless of write order
- **WHEN** keys are written in the order `raw/c`, `raw/a`, `raw/b`
- **THEN** `list("raw/")` returns `["raw/a", "raw/b", "raw/c"]`

#### Scenario: Empty prefix and no matches
- **WHEN** `list("")` is called on a store with two keys, and `list("zzz/")` is called
- **THEN** the first returns both keys sorted and the second returns `[]`

### Requirement: Key convention helper
The system SHALL provide `validate_key(key)` that accepts keys that are non-empty, `/`-separated, with no leading `/`, no empty segment, no `.` or `..` segment and no backslash, and raises `InvalidKey` (a subclass of `ObjectStoreError`) otherwise. This convention is a project rule; the port SHALL NOT claim that S3 requires it.

#### Scenario: Valid key
- **WHEN** `validate_key("raw/0f3a.pdf")` is called
- **THEN** it returns without raising

#### Scenario: Invalid keys
- **WHEN** `validate_key` is called with `""`, `"/raw/a"`, `"raw//a"`, `"raw/../a"`, `"raw/./a"` or `"raw\\a"`
- **THEN** each call raises `InvalidKey`

### Requirement: Local filesystem adapter
The system SHALL provide `LocalFsStore` in `rag.adapters.localfs` that stores each key as a file under a configured root directory. It SHALL reject keys that fail `validate_key` with `InvalidKey` and SHALL NOT read or write outside its root.

#### Scenario: Root escape is rejected
- **WHEN** `put("../outside", b"x")` is called
- **THEN** `InvalidKey` is raised and no file is created outside the root

#### Scenario: Interrupted write leaves nothing visible
- **WHEN** a `put` fails part-way through writing the data
- **THEN** no object exists under that key, `list` does not return a temporary file, and a previously stored object under the same key is unchanged

#### Scenario: Permission failure is wrapped
- **WHEN** the root directory is not writable and `put` is called
- **THEN** `ObjectStoreError` is raised with the `OSError` as `__cause__`

### Requirement: S3 adapter
The system SHALL provide `S3ObjectStore` in `rag.adapters.s3` built on boto3, configured with a bucket and an optional endpoint URL and region. Credentials SHALL come from boto3's default resolution and SHALL NOT be read from `config.yaml`. It SHALL NOT impose the key convention beyond what S3 itself requires.

#### Scenario: Works against an S3-compatible endpoint
- **WHEN** the adapter is pointed at a local moto server and the shared contract suite runs
- **THEN** every contract scenario passes

#### Scenario: Keys outside the project convention are not rejected
- **WHEN** `put("raw//a", b"x")` is called on the S3 adapter
- **THEN** the object is stored and readable, because S3 permits that key

#### Scenario: Large listing is complete
- **WHEN** more keys than a single S3 list page returns are stored
- **THEN** `list` returns all of them, sorted

### Requirement: One contract suite runs against every adapter
The repository SHALL contain a single parametrised test suite that exercises the port contract against `LocalFsStore` and against `S3ObjectStore` backed by a moto server over HTTP. Behaviour that only one backend can exhibit SHALL be tested in separate adapter-specific tests.

#### Scenario: Both adapters pass the same tests
- **WHEN** the contract suite is run
- **THEN** each contract test runs once per adapter and all pass

#### Scenario: Suite needs no cloud account
- **WHEN** the suite is run with no network access beyond localhost and no real AWS credentials
- **THEN** it passes

