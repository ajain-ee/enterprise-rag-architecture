## MODIFIED Requirements

### Requirement: ObjectStore port is key-based and provider-agnostic
The system SHALL provide an `ObjectStore` abstract class in `rag.ports` with `put(key, data)`, `put_if_absent(key, data)`, `get(key)`, `exists(key)`, `list(prefix)` and `delete(key)`. `data` and `get` results SHALL be `bytes`, keys SHALL be `str`, `put_if_absent` SHALL return `bool`, and no method signature or return value SHALL contain a provider-specific type.

#### Scenario: Round trip
- **WHEN** `put("raw/a.pdf", b"hello")` is called and then `get("raw/a.pdf")`
- **THEN** `get` returns exactly `b"hello"`

#### Scenario: Empty object
- **WHEN** `put("raw/empty", b"")` is called and then `get("raw/empty")`
- **THEN** `get` returns `b""` and `exists("raw/empty")` is true

#### Scenario: Unicode and spaces in keys
- **WHEN** an object is stored under `raw/résumé 1.txt`
- **THEN** `get` returns its bytes and `list("raw/")` includes that exact key

## ADDED Requirements

### Requirement: put_if_absent creates an object only when the key is free
`put_if_absent(key, data)` SHALL store `data` under `key` and return `True` when no object exists under `key`. When an object already exists it SHALL return `False` and SHALL leave the stored bytes unchanged. The check and the write SHALL be one atomic operation on each adapter, not a separate `exists` followed by `put`. An existing key is a normal outcome and SHALL NOT raise. Any other failure SHALL raise `ObjectStoreError` with the provider exception as `__cause__`.

#### Scenario: Free key is created
- **WHEN** `put_if_absent("raw/a", b"one")` is called on an empty store
- **THEN** it returns `True` and `get("raw/a")` returns `b"one"`

#### Scenario: Existing key is not replaced
- **WHEN** `put_if_absent("raw/a", b"one")` is followed by `put_if_absent("raw/a", b"two")`
- **THEN** the second call returns `False` and `get("raw/a")` returns `b"one"`

#### Scenario: Key written by plain put counts as existing
- **WHEN** `put("raw/a", b"one")` is followed by `put_if_absent("raw/a", b"two")`
- **THEN** the call returns `False` and `get("raw/a")` returns `b"one"`

#### Scenario: Empty data is stored
- **WHEN** `put_if_absent("raw/empty", b"")` is called on an empty store
- **THEN** it returns `True` and `exists("raw/empty")` is true

#### Scenario: Deleted key is free again
- **WHEN** a key is created with `put_if_absent`, deleted, and `put_if_absent` is called again with other bytes
- **THEN** the second call returns `True` and `get` returns the new bytes

#### Scenario: Unmapped provider failure is wrapped
- **WHEN** the S3 adapter is configured with a bucket that does not exist and `put_if_absent` is called
- **THEN** `ObjectStoreError` is raised, it is not `ObjectNotFound`, and `__cause__` is the botocore `ClientError`

### Requirement: Local adapter creates without replacing and leaves no partial object
`LocalFsStore.put_if_absent` SHALL validate the key like `put`, write the bytes to a temporary file in the target directory, and publish it under the final name with an operation that fails when the name exists, so a concurrent or earlier object is never replaced. The temporary file SHALL be removed on every path, and `list` SHALL never return it.

#### Scenario: Failure mid-write leaves nothing
- **WHEN** writing the data fails part-way during `put_if_absent`
- **THEN** no object exists under the key, `list` returns no temporary file, and `ObjectStoreError` is raised with the `OSError` as `__cause__`

#### Scenario: Existing file survives a losing create
- **WHEN** `put_if_absent` is called on a key that already holds bytes
- **THEN** it returns `False`, the original bytes are unchanged, and no temporary file remains in the directory

#### Scenario: Invalid key is rejected
- **WHEN** `put_if_absent("../outside", b"x")` is called
- **THEN** `InvalidKey` is raised and no file is created outside the root

### Requirement: S3 adapter uses a conditional write
`S3ObjectStore.put_if_absent` SHALL issue a single `PutObject` with the `If-None-Match: *` precondition and SHALL map a `412 PreconditionFailed` response to a `False` return. It SHALL NOT implement the operation as `exists` followed by `put`. The documented limit is that the precondition is verified against moto only; real S3 and other S3-compatible endpoints are not tested, and an endpoint that ignores the header would overwrite.

#### Scenario: Precondition is honoured by the test server
- **WHEN** `put_if_absent` is called twice for one key against the moto server with different bytes
- **THEN** the first returns `True`, the second returns `False`, and `get` returns the first bytes

#### Scenario: Other client errors are not swallowed
- **WHEN** the server answers with an error other than `412`
- **THEN** `ObjectStoreError` is raised and the return value is not `False`

### Requirement: The shared contract suite covers put_if_absent
The single parametrised contract suite SHALL include the `put_if_absent` scenarios above and run them against `LocalFsStore` and against `S3ObjectStore` backed by a moto server, so a new adapter inherits them by adding one fixture parameter.

#### Scenario: Both adapters pass the same create-only tests
- **WHEN** the contract suite is run
- **THEN** each `put_if_absent` test runs once per adapter and all pass
