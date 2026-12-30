# ADR-0005: `SourceConnector` and `ObjectStore` ports

- Status: Proposed
- Phase: 1 — Data Platform Foundation
- Date: 2026-12-30
- Changes: none yet

## Context
ADR-0001 put model-facing capabilities behind ports. Data ingestion has the same need: sources vary (drop folder, API, later S3 or SharePoint), and storage must move from a local disk to S3, ADLS or GCS without touching business logic. `AGENTS.md` currently lists four ports (`LLMClient`, `Embedder`, `VectorStore`, `Reranker`).

## Decision
- **`SourceConnector`** (`src/rag/ports/`): `discover()` returns candidate documents with metadata; `fetch(candidate)` returns bytes plus headers (ETag, Last-Modified, content type). Adapters: drop folder and EDGAR in Phase 1. Connectors never write storage or the registry.
- **`ObjectStore`** (`src/rag/ports/`): key-based `put`, `get`, `exists`, `list`, `delete`. Callers use keys such as `raw/<sha256>.pdf`, never filesystem paths. Phase 1 adapter: local filesystem.
- **Contract tests** run the same suite against the local adapter and an S3-style backend using **moto** in-process, to prove the port is not a thin wrapper over `pathlib`.
- **Candidate libraries** for a cloud-capable adapter: `fsspec` (with `s3fs`, `adlfs`, `gcsfs`) or Apache OpenDAL. Chosen when the first non-local adapter is written.
- **Update `AGENTS.md`** to list the new ports once this ADR is accepted.

## Alternatives considered
- **MinIO as the local S3.** Rejected: the `minio/minio` GitHub repository is archived (last release 2025-10-15) and AGPL-licensed.
- **LocalStack.** Rejected: its main repository is archived (checked 2026-12-30 via the GitHub API).
- **SeaweedFS, Azurite, fake-gcs-server.** Maintained and permissively licensed; kept as optional spikes, not required for Phase 1.
- **Using `pathlib` directly.** Fastest, but forecloses the cloud move.
- **dlt or Airbyte as the connector layer.** Not rejected: dlt is a Phase 1 spike for comparison (P1.S15); a hand-written port comes first so the problems are understood.

## Consequences
- Easier: adding a source or a storage backend is a new adapter; ingestion code is unchanged.
- Harder: two new abstractions to maintain and test; keys-only discipline must be enforced in review.
- Local emulators differ from real services in edge cases (consistency, permissions, eventing). A green local run is evidence about our logic, not about the cloud.

## Evidence to accept
- Drop folder and EDGAR both run through the same pipeline with no source-specific code downstream.
- The `ObjectStore` contract suite passes on the local adapter and on moto.
- No module outside the adapter touches storage paths directly.
