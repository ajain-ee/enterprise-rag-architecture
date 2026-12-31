# Cloud Portability Map

> Status: exploratory reference (not an ADR). Product names change, patterns do not.
> Each concept is learned once locally, behind a port or an open format, so the same
> design transfers to AWS, Azure or GCP. Verify product names and capabilities against
> current vendor docs before relying on them in a real project.

```
CONCEPT              LOCAL (here)            AWS                      AZURE                    GCP
───────              ────────────            ───                      ─────                    ───
Object store (raw)   filesystem (see below)  S3                       ADLS Gen2 / Blob         GCS
Table format         Parquet -> Iceberg      Iceberg on S3 / Glue     Delta on ADLS / Fabric   Iceberg / BigLake
Catalog / registry   registry table          Glue Data Catalog        Purview / Unity Catalog  Dataplex
Warehouse / SQL      DuckDB + dbt            Athena / Redshift        Synapse / Fabric         BigQuery
Ingestion / ELT      httpx -> dlt            Glue / AppFlow / DMS     Data Factory             Dataflow / Datastream
Orchestration        Dagster (or CLI)        MWAA (Airflow) / SFN     Data Factory / Airflow   Composer (Airflow)
Event trigger        file watcher / sensor   S3 event + Lambda        Event Grid + Function    Pub/Sub + Function
Doc parsing          Docling / pdfium        Textract                 Document Intelligence    Document AI
Vector index         Qdrant                  OpenSearch / pgvector    Azure AI Search          Vertex Vector Search
Secrets              .env                    Secrets Manager          Key Vault                Secret Manager
Lineage / quality    dbt tests, OpenLineage  Glue DQ / DataZone       Purview                  Dataplex
```

## Portability rules

1. **Keys, not paths.** Storage code takes object keys (`raw/rbi/<document_id>/v1.pdf`) behind an
   `ObjectStore` interface. Local filesystem is one implementation; S3 / ADLS / GCS are others.
2. **SQL and open formats are the contract.** dbt, Parquet and Iceberg / Delta are accepted
   on every platform. Avoid vendor-specific storage formats.
3. **Orchestration describes the graph, not the compute.** The scheduler tracks and triggers;
   the work itself is plain Python or SQL that can run anywhere.
4. **Provider choice lives in config and adapters**, consistent with ADR-0001.

## Local object-store options (checked 2026-12-30 via GitHub API)

These are maintenance and licence facts, not quality assessments. Re-check before adopting.

| Option | Archived? | Last push | Licence | Role |
|---|---|---|---|---|
| MinIO (`minio/minio`) | **Yes** | 2026-04 (last release 2025-10-15) | AGPL-3.0 | **Rejected**: archived and AGPL |
| LocalStack (`localstack/localstack`) | **Yes** | 2026-03 | n/a | **Rejected**: main repo archived |
| SeaweedFS | No | 2026-12-30 | Apache-2.0 | Optional spike: real S3-compatible network store |
| moto | No | 2026-12-29 | Apache-2.0 | In-process S3 mock for pytest (contract tests for `ObjectStore`) |
| Azurite | No | 2026-12-24 | MIT | Azure Blob / ADLS emulator (optional) |
| fake-gcs-server | No | 2026-12-07 | BSD-2 | GCS emulator (optional) |
| Apache OpenDAL | No | 2026-12-30 | Apache-2.0 | Storage abstraction library, not an emulator; candidate for the `ObjectStore` adapter, alongside `fsspec` |

**Decision (proposed):** Phase 1 ships a local-filesystem `ObjectStore` adapter whose interface speaks
keys, not paths, and verifies the port contract against an S3-style backend with moto in tests.
No object-store container is required. SeaweedFS or Azurite stay optional spikes.
A MinIO-rejected note belongs in the `ObjectStore` ADR.

## Related

- `docs/adr/0001-local-first-with-provider-ports.md`
- `docs/ai-tooling-landscape.md`
- `PLAN.md` Phases 1, 4, 5, 15
