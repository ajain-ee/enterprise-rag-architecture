## Context

ADR-0003 fixes the storage model: raw bytes are immutable and content-addressed (`raw/<sha256>.<ext>`), failures go to a quarantine, and `data/landing/` is a human drop folder that is a connector input, not a store. ADR-0004 (Proposed) names the `ObjectStore` port, a local adapter, and an S3-style backend tested with moto. Existing ports (`LLMClient`, `Embedder`) show the house style: an ABC in `src/rag/ports/`, a port-level error class, adapters in `src/rag/adapters/<provider>/` that never leak provider types.

Goal of the project here is to learn patterns and tools without cloud cost, so the contract suite is the real deliverable and every backend must run on localhost.

## Goals / Non-Goals

**Goals:**
- A small port whose behaviour is pinned by one shared contract suite.
- Two adapters (local filesystem, S3 via boto3) that both pass it.
- Error categories callers can rely on, with the raw provider error always reachable.
- Backend chosen by validated config.
- A moto fixture that later S3-speaking adapters (s3fs, OpenDAL) can reuse unchanged.

**Non-Goals:**
- fsspec or OpenDAL adapters (deferred optional spike).
- `stat`, size or checksum methods, streaming, multipart, metadata, tags, locking.
- Retries or backoff inside adapters.
- Any connector, registry, hashing or quarantine logic.
- Real cloud accounts, credentials in config, or IAM behaviour.

## Decisions

**1. Contract port, not a thin S3 wrapper.** Callers catch `ObjectNotFound`, not `FileNotFoundError` or `ClientError`. The category is normalised; the detail is not hidden. Every mapped error is raised with `raise ... from err`, so `__cause__` carries the provider exception (S3 error code, HTTP status, request id). Errors not recognised as a known category become a plain `ObjectStoreError` with the original as `__cause__`. Alternative considered: expose provider errors directly (honest but callers become S3-shaped and the port is not swappable); rejected.

**2. Method semantics follow real S3 where S3 is well defined.**
- `put` overwrites. With content-addressed keys, same key means same bytes, so overwrite is harmless; policing "different bytes under an existing key" belongs to the connector (P1.S3), not the store.
- `delete` of a missing key succeeds silently, as S3 does. Retry after a crash (for example a quarantine move) must not fail.
- `list(prefix)` is a pure string prefix over keys, returns `list[str]` sorted lexicographically. The local adapter walks the tree and filters; it does not treat the prefix as a directory.
- `exists` returns a bool and raises only on genuine failures (permissions, unreachable endpoint).
- Alternatives: `overwrite=False` flag with conditional writes (S3 now supports `If-None-Match`, but it adds surface we do not need yet); strict delete (catches typos, but makes retries awkward). Both deferred.

**3. Key convention is ours, not the port's.** `validate_key(key)` lives next to the port and encodes: non-empty, `/`-separated, no leading `/`, no empty segments, no `..` or `.` segment, no backslash. Callers use it when they build keys. The port does not claim S3 requires it (S3 allows such keys). `LocalFsStore` additionally calls it and rejects violators with `InvalidKey` (a subclass of `ObjectStoreError`), because local disk needs the guard against escaping its root; it also checks that the resolved path stays under the root. `S3ObjectStore` does not enforce it. This is a deliberate, documented divergence, covered by adapter-specific tests. The shared contract tests only use convention-valid keys.

**4. Local adapter writes atomically.** `put` writes to a temp file in the same directory, then `os.replace` onto the target, so an interrupted write never leaves a partial object under a valid key. Parent directories are created on demand. `list` ignores temp files. `get` on a path that is a directory is treated as not found.

**5. S3 adapter is boto3 with an explicit endpoint.** Constructor takes `bucket`, optional `endpoint_url`, optional `region`; credentials come from boto3's default chain, never from `config.yaml`. Mapping: `get_object` `NoSuchKey` becomes `ObjectNotFound`; `exists` uses `head_object` and treats 404 as false; `delete_object` is naturally idempotent; `list` uses the paginator and sorts. Everything else (`NoSuchBucket`, `AccessDenied`, throttling, timeouts, `EndpointConnectionError`) is wrapped in `ObjectStoreError`. The adapter does not retry beyond boto3's own defaults and never swallows an error. Alternatives: fsspec or OpenDAL now (a bigger decision than this story needs; picked after a spike, see Open Questions); boto3 only inside tests (would make "passes against both" partly scaffolding).

**6. moto runs as a server, not a decorator.** A session-scoped fixture starts `ThreadedMotoServer` on a free port and sets dummy AWS credentials via environment for the test. A per-test fixture creates a uniquely named bucket. `@mock_aws` only patches botocore in-process, so it would not serve s3fs (aiobotocore) or OpenDAL (Rust); an HTTP endpoint serves all of them. The cost is a socket and a thread in tests; the benefit is that adding adapters later changes only the parametrisation.

**7. One parametrised contract suite plus adapter-specific tests.** `tests/adapters/object_store/contract.py` (or equivalent) holds the shared tests; a fixture parametrised over `localfs` and `s3` supplies the store. Behaviour that only one backend can show lives in separate files: S3 `NoSuchBucket` wrapping with `__cause__`, local `InvalidKey` and root-escape rejection, local atomic write, local permission error wrapping. Differences stay visible rather than flattened. If moto cannot simulate access-denied, that case is omitted rather than faked.

**8. Config selects the backend.** `StoreSettings` (frozen, `extra="forbid"`) has `backend: Literal["localfs", "s3"]`, a `localfs` block (`root: Path`, default `data/store`) and an optional `s3` block (`bucket`, optional `endpoint_url` validated as http(s), optional `region`). Validation fails at load if `backend` is `s3` and the `s3` block is missing or has an empty bucket. `AppSettings.store` defaults to `localfs` at `data/store` so existing configs and tests stay valid. A small `build_object_store(settings.store)` factory in `src/rag/adapters/` returns the right adapter; business logic only sees the port. No credentials appear in config. Alternative: required `store` section (breaks every existing config for no gain).

**9. Layout follows the repo convention.** `ports/object_store.py`; `adapters/localfs/object_store.py`; `adapters/s3/object_store.py`. No separate `storage/` package. `data/store/` is the local root, separate from `data/landing/`, and is gitignored.

## Risks / Trade-offs

- [Emulator is not S3] moto differs from AWS in consistency, IAM, throttling and latency → record in the ADR amendment that green tests are evidence about our logic and API shape, not cloud readiness.
- [Contract drifts toward the lowest common denominator] → only pin behaviours that are well defined on both; keep provider-specific behaviour in adapter-specific tests; always preserve `__cause__`.
- [Error mapping hides detail or guesses wrong] → map only codes we have verified (`NoSuchKey`, 404 on head); everything else is wrapped generically with the original attached.
- [Key convention enforced only locally] → documented divergence with tests; callers are expected to use `validate_key`. Risk that a key valid on S3 is rejected locally is accepted: our own keys follow the convention.
- [Bytes-only API bakes in a memory assumption] → fine at tens of MB on 16 GB; streaming is a deliberate later addition, noted in the ADR amendment.
- [Server-mode moto flakiness (port clash, slow start)] → bind to a free port, wait for readiness in the fixture, and scope the server per session.
- [New dependency `boto3`] → not cloud-only (any S3-compatible endpoint), recorded in the ADR amendment as `AGENTS.md` requires.

## Migration Plan

Additive. Existing `config.yaml` files remain valid because `store` has defaults. Nothing consumes the store yet, so there is nothing to migrate or roll back; reverting the change removes the port, adapters, config section and dependencies.

## Open Questions

- Which general cloud-capable adapter (fsspec, OpenDAL) becomes the default for non-S3 backends? Deferred to the optional comparison spike (proposed as P1.S17 in 1F, needs approval to edit `PLAN.md`); Phase 1D shows whether DuckDB wants to read the store through fsspec.
- Does S7 (`corpus verify`) need `stat` or a checksum? Assumed no at 25 files; revisit at S7.
- Should ADR-0004 be accepted at P1.S4? Plan: yes, once all three ports exist and its evidence list can be checked; `AGENTS.md` port list is updated then.
