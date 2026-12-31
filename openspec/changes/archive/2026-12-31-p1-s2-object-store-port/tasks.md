## 1. Dependencies and repo hygiene

- [x] 1.1 `uv add boto3` and `uv add --dev "moto[server]"`; confirm `uv.lock` updates
- [x] 1.2 Add `data/store/` to `.gitignore` and confirm `git status` ignores a file created there

## 2. Port

- [x] 2.1 Create `src/rag/ports/object_store.py` with `ObjectStore` ABC (`put`, `get`, `exists`, `list`, `delete`), `ObjectStoreError`, `ObjectNotFound`, `InvalidKey`
- [x] 2.2 Add `validate_key` implementing the key convention (non-empty, no leading `/`, no empty, `.` or `..` segment, no backslash)
- [x] 2.3 Export the new names from `rag.ports`
- [x] 2.4 `tests/ports/test_object_store_port.py`: valid and invalid keys per spec; error hierarchy (`ObjectNotFound` and `InvalidKey` are `ObjectStoreError`)

## 3. Local filesystem adapter

- [x] 3.1 Create `src/rag/adapters/localfs/` with `LocalFsStore(root)`: key to path mapping, `validate_key` and resolved-path-under-root check raising `InvalidKey`
- [x] 3.2 Implement atomic `put` (temp file in same directory, `os.replace`), `get`, `exists`, `delete` (idempotent), `list` (string-prefix over a tree walk, ignores temp files, sorted)
- [x] 3.3 Map `FileNotFoundError` (and directory-as-file) to `ObjectNotFound`, other `OSError` to `ObjectStoreError`, always with `from err`

## 4. S3 adapter

- [x] 4.1 Create `src/rag/adapters/s3/` with `S3ObjectStore(bucket, endpoint_url=None, region=None)` using boto3 default credential resolution
- [x] 4.2 Implement `put`, `get` (`NoSuchKey` to `ObjectNotFound`), `exists` (`head_object`, 404 is false), `delete`, `list` (paginator, sorted)
- [x] 4.3 Wrap every other `ClientError` / `BotoCoreError` in `ObjectStoreError` with `from err`; no retries or swallowing added by the adapter

## 5. Config

- [x] 5.1 Add `LocalFsSettings`, `S3Settings` and `StoreSettings` to `src/rag/config/models.py` (frozen, `extra="forbid"`, backend `Literal`, bucket non-empty, http(s) `endpoint_url`, `s3` block required when backend is `s3`); add `AppSettings.store` with a `localfs` / `data/store` default; export from `rag.config`
- [x] 5.2 Add a `store:` section to `config.yaml` (backend `localfs`, root `data/store`)
- [x] 5.3 Add `build_object_store(settings)` in `src/rag/adapters/` returning `LocalFsStore` or `S3ObjectStore`
- [x] 5.4 Extend `tests/config/test_loader.py`: default store, S3 without bucket, unknown backend, bad endpoint URL, unknown key, valid S3 block; add a factory test for each backend

## 6. Contract suite

- [x] 6.1 Add fixtures in `tests/adapters/` (conftest): session-scoped `ThreadedMotoServer` on a free port with readiness wait, dummy AWS env vars, per-test unique bucket, and an `object_store` fixture parametrised over `localfs` (`tmp_path`) and `s3`
- [x] 6.2 Write the shared contract tests from `specs/object-store/spec.md`: round trip, empty object, unicode keys, missing get, exists lifecycle, overwrite, idempotent delete, list prefix / partial prefix / sorted / empty prefix, mapped error cause
- [x] 6.3 Adapter-specific tests, localfs: root escape and invalid keys, interrupted write leaves nothing and keeps old object, temp files not listed, permission error wrapped with `OSError` cause
- [x] 6.4 Adapter-specific tests, s3: `NoSuchBucket` wrapped as `ObjectStoreError` (not `ObjectNotFound`) with `ClientError` cause, convention-violating key like `raw//a` is stored, listing beyond one page returns all keys sorted, unreachable endpoint wrapped
- [x] 6.5 Confirm the suite passes with no network beyond localhost and no real AWS credentials in the environment

## 7. Docs

- [x] 7.1 Add a "P1.S2" amendment to `docs/adr/0004-ingestion-ports-and-pdf-library.md`: contract port with preserved cause, boto3 reference adapter and why (not cloud-only), moto server mode and why, bytes-only, key convention as project rule, fsspec/OpenDAL deferred, emulator limits (green tests are not cloud readiness). Leave status Proposed; note acceptance at P1.S4
- [x] 7.2 Record the decisions and the deferred P1.S17 spike suggestion in Basic Memory (`enterprise-rag`); do not edit `PLAN.md` without approval

## 8. Verify

- [x] 8.1 `uv run pytest` passes
- [x] 8.2 `uv run ruff check .` not run (ruff is not installed or enabled in this repo); `uv run validate-agent-context` passes
- [x] 8.3 Grep confirms `boto3` is imported only under `src/rag/adapters/s3/` and no module outside `adapters/` touches store paths
- [x] 8.4 `openspec validate p1-s2-object-store-port` passes
