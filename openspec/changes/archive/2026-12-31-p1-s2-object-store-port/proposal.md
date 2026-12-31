## Why

Phase 1 needs somewhere to keep raw bytes (ADR-0003: immutable, content-addressed `raw/<sha256>.<ext>`, plus quarantine), and P1.S3 to S7 all read or write that place. Nothing exists yet. If callers use filesystem paths from day one, moving to S3, ADLS or GCS later means rewriting them, which breaks the project's "local by default, cloud-portable by design" rule. A port with only one implementation also proves nothing, so this story builds the port and two adapters behind one shared contract.

## What Changes

- Add an `ObjectStore` port (`put`, `get`, `exists`, `list`, `delete`; bytes in and out) with `ObjectStoreError` and `ObjectNotFound`. Errors normalise the category and keep the provider error as `__cause__`; unrecognised provider failures are wrapped, never swallowed or guessed.
- Add `LocalFsStore` (`adapters/localfs/`): keys map to files under a configured root, writes are atomic (temp file then rename), and a key that would escape the root is rejected.
- Add `S3ObjectStore` (`adapters/s3/`) on boto3 with a configurable bucket and `endpoint_url`. It is real adapter code, not test scaffolding.
- Add one parametrised contract suite that runs against both adapters, with S3 served by a moto server (HTTP on localhost) so later S3-speaking adapters can reuse the same fixture. Adapter-specific tests sit beside it so real S3 behaviour stays visible.
- Add a `validate_key` helper that encodes the project's key convention (`/`-separated, no empty segments, no `..`, no leading `/`). The convention is ours; the port does not claim S3 requires it.
- Add a `store` section to `config.yaml` and the typed settings (backend `localfs` or `s3`, with per-backend fields), validated at load time. Defaults keep existing configs valid.
- Add `data/store/` to `.gitignore`.
- Amend ADR-0004 with a "P1.S2" section recording the decisions. The ADR stays Proposed until P1.S4.

## Capabilities

### New Capabilities
- `object-store`: the `ObjectStore` port contract (behaviours, error categories, cause preservation, key convention) and what both Phase 1 adapters must satisfy.

### Modified Capabilities
- `config-loader`: settings gain a `store` section with backend selection and per-backend validation.

## Impact

- New code: `src/rag/ports/object_store.py`, `src/rag/adapters/localfs/`, `src/rag/adapters/s3/`; `src/rag/config/models.py` and `__init__.py` gain store settings. New tests under `tests/ports/`, `tests/adapters/` and `tests/config/`.
- Dependencies: `boto3` (runtime), `moto[server]` (dev). boto3 is not cloud-only (it talks to any S3-compatible endpoint), but it is recorded in the ADR-0004 amendment per `AGENTS.md`.
- Config and repo: `config.yaml`, `.gitignore`. Docs: ADR-0004 amendment.
- Not in this change: fsspec and OpenDAL adapters (a later optional comparison spike, proposed as P1.S17 pending approval to edit `PLAN.md`), `stat` or checksum methods, streaming, metadata, retries, and any connector, registry or ingest logic.
- Later steps: S3 writes `raw/<sha256>.<ext>` through this port; S4 uses a `quarantine/` key prefix; S6 and S7 record and re-hash stored objects.
