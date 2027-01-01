## Context

ADR-0003 (amended 2026-12-31) made the raw object key readable and versioned (`raw/<source>/<document_id>/v<N>.<ext>`) and moved the sha256 into the registry. Idempotency is therefore a registry lookup: hash the incoming bytes, compare with `latest_version`, store only if different. S1 gave us the manifest, S2 the `ObjectStore` port with two adapters, S2b and S2c the registry (`versions`, `fetch_events`, `FetchOutcome`) with migrations.

What exists today: `LocalFsStore.put` writes a temp file and `os.replace`s it, so it overwrites; `S3ObjectStore.put` is a plain `put_object`; `Registry.record_version` allocates `version_no` itself; `Registry.list_documents()` returns the intent rows including `issuer` and `filename`. The manifest `filename` column is a path relative to `data/landing/` (for example `rbi/MD….pdf`), and `data/landing/` holds the real files in `rbi/` and `certin/` subfolders.

Two systems have to be updated for one logical event (bytes in the store, a row in the registry) and no transaction spans both. The design is mostly about what happens when a run dies between the two.

## Goals / Non-Goals

**Goals:**
- Running ingest twice leaves the same end state: no second object, no new version, one more `unchanged` event per file.
- A file changed in place becomes `v<N+1>`; every earlier version stays readable.
- A crash at any point leaves at worst an unrecorded object, never a registry row without bytes, and the next run recovers.
- A connector port that EDGAR (S5) can implement without touching the ingest step, and a seam where S4 plugs in gates.
- Failures are per file; one bad file does not stop the run.

**Non-Goals:**
- PDF sniffing, opening the PDF, quarantine and reason codes (S4).
- HTTP, rate limiting and conditional GET (S5).
- `corpus verify` and the lockfile (S7); S3 only makes orphans detectable, it does not sweep them.
- Streaming, multipart, skip-by-mtime optimisation (the port is bytes-only; 25 files on a 16 GB machine).
- Concurrent ingest. DuckDB's single-writer lock turns it into a readable error.
- Changing `corpus manifest check --files`, which keeps its own `LANDING_DIR` constant.

## Decisions

**1. The pipeline is a short, ordered sequence per file, and the registry row is the commit point.**

```
discover ──► for each candidate (sorted by name):
               match filename ──no──► event UNREGISTERED
                  │yes
               fetch bytes ──error──► event FAILED
                  │
               sha256
                  │
               gates (empty in S3) ──reject──► event FAILED(reason)
                  │
               same hash as latest? ──yes──► event UNCHANGED
                  │no
               key = raw/<source>/<id>/v<N>.<ext>   N = latest+1 or 1
                  │
               put_if_absent(key) ─ True ─────────┐
                  │False                          │
               get(key), sha compare              │
                  ├ equal ──► adopt ───────────────┤
                  └ differ ─► event FAILED         │
                                                  ▼
                                   record_version  (COMMIT POINT)
                                                  ▼
                                   check version_no == N
                                                  ▼
                                      event STORED
```

Bytes first, row last. A crash before the row leaves an object nobody points at, which is harmless to readers and healed on the next run. The opposite order could leave a row pointing at nothing, which makes the registry lie. This is the write-then-publish rule that lakehouse commit protocols use.

Alternative: record the row first in a `pending` state and flip it after the put. It avoids orphan objects but needs a state column and a second write, for a failure the adoption path already covers.

**2. `put_if_absent` returns `bool` rather than raising.** With readable `v<N>` keys, "key already exists" is an expected outcome with two causes that look identical to the store: an earlier interrupted run wrote the same bytes, or something else wrote different bytes. Only the caller, holding the hash, can tell. Raising would force exception-driven control flow on the normal resume path. Any other failure still raises `ObjectStoreError`.

Alternatives: `exists` then `put` (racy, and the S2 contract says `put` overwrites); make `put` itself create-only (breaks the S2 contract and its tests).

**3. Adopt on a hash match, fail on a mismatch.** On `False`, ingest calls `get` and hashes the existing bytes. Equal: record the version for that key without writing (adoption). Different: `FAILED`, no row, no overwrite. Adoption is what makes the crash window harmless; failing on a mismatch is what makes overwriting impossible. This puts `get` on the ingest path for the first time (until now only S7 was going to read).

Alternative: fail on any existing key and let `corpus verify` clean up. Simpler, but every crash would need manual work before the next run.

**4. Local atomic create: temp file plus hard link.** `LocalFsStore.put` relies on `os.replace`, which replaces. For create-only, write the temp file in the target directory, then `os.link(tmp, final)`: it raises `FileExistsError` when the name exists, and when it succeeds the content is already complete, so no reader ever sees a partial file. The temp file is unlinked in a `finally` on every path. Alternative: `open(final, "xb")` gives create-only but exposes a half-written file to a concurrent reader and leaves one behind on a crash. If a filesystem does not support hard links, `os.link` raises `OSError`, which surfaces as `ObjectStoreError`; the macOS and Linux filesystems we use do support it.

**5. S3 atomic create: conditional `PutObject`.** Pass `IfNoneMatch="*"`. `412 PreconditionFailed` means the key exists and maps to `False`. A probe on 2027-01-01 against moto 5.2.7 with boto3 1.45.11 confirmed: first put 200, second 412, original bytes intact. Other errors, including the `409 ConditionalRequestConflict` that real S3 can return for racing writers, are wrapped as `ObjectStoreError` and never turned into `False`. Only moto was tested; real S3 and S3-compatible servers may differ, and an endpoint that ignores the header would overwrite. The spec records this as a limit, in the same style as ADR-0004's S2 amendment.

Alternative: `exists` then `put` fallback; not needed since moto honours the header.

**6. The connector port is small and read-only.** `rag/ports/source_connector.py`:

```
Candidate:   locator: str, name: str, size_bytes: int, modified_at: datetime | None
FetchedItem: data: bytes, headers: Mapping[str, str]
SourceConnector: discover() -> list[Candidate];  fetch(Candidate) -> FetchedItem
SourceError, SourceNotFound(SourceError)      # preserve __cause__
```

`name` is the relative, `/`-separated path used to match the manifest; `locator` is whatever identifies the item in its source (an absolute path here, a URL for EDGAR). Headers are a plain string mapping so EDGAR can return `ETag` and `Last-Modified` without a port change; the drop folder returns only `Last-Modified` from mtime. The connector never writes storage or the registry (ADR-0004), and it does not know about the manifest: the match happens in the ingest step, as the ADR-0004 amendment says.

**7. Drop-folder connector behaviour.** `Path.rglob`, regular files only, sorted by `name`. Any path segment beginning with `.` is skipped, because macOS leaves `.DS_Store` files in folders a person has opened in Finder. A path whose resolved location is outside the root is skipped (a symlink out of the folder), using the same `is_relative_to` check as `LocalFsStore`. A missing root raises `SourceError` rather than returning an empty list, so a typo in `landing_dir` is not mistaken for "nothing to ingest".

**8. Matching is exact equality of `name` and the manifest `filename`.** No case folding, no basename fallback. A browser download renamed `file (1).pdf` will show up as `unregistered` with its name, which is the signal to rename it. A fuzzy rule would silently attach the wrong bytes to a regulatory document, which is worse than a report line. The ingest step reads documents from `Registry.list_documents()` and never reads the manifest, so the registry stays the single source the run depends on; the CLI tells the user to run `registry sync` first.

**9. Object key.** `raw/<source>/<document_id>/v<N>.<ext>`.
- `<source>`: the issuer lowercased with non-alphanumerics removed (`RBI` becomes `rbi`, `CERT-In` becomes `certin`), which matches the `document_id` prefixes. The value of a source segment is prefix-level permissions and lifecycle rules.
- `<ext>`: the manifest `filename` suffix, lowercased, without the dot. Not sniffed; sniffing is S4.
- `validate_key` still applies (`LocalFsStore` enforces it).

Alternative: drop `<source>` since `document_id` already carries it. Rejected for now: the redundancy is cheap and the prefix is the unit cloud permissions attach to.

**10. Ingest returns a result object and writes one event per candidate.**

```
IngestResult: items: list[ItemResult], documents_without_file: int
ItemResult:   name, outcome: FetchOutcome, document_id | None,
              version_no | None, detail | None
counts: stored / unchanged / unregistered / failed  (derived from items)
```

Every candidate produces exactly one `fetch_events` row, including `unchanged`. Versions describe what exists; events describe what we did. Without the `unchanged` event, a run that found nothing new would leave no trace. If an event cannot be written, the run aborts with `RegistryError`: a run that cannot log is not one we can trust.

**11. Gates are a seam, not a feature.** `Gate = Callable[[Candidate, bytes], GateRejection | None]`, passed to the ingest step as a tuple that defaults to empty. `None` means pass; a `GateRejection(reason)` means stop. Gates run after the hash and before any write. In S3 a rejection is reported as `FAILED` with the reason; S4 will introduce the quarantine outcome and the object. The seam costs one loop and one parameter now, and avoids S4 rewriting the core.

**12. `version_no` consistency check.** The key uses `N = latest + 1`, but `record_version` allocates its own number inside its transaction. They can only differ if another writer slipped in, which is unsupported. Ingest compares the returned `version_no` with `N`, and on a mismatch reports `FAILED` naming both numbers rather than leaving a key and a row that disagree silently. The cost is that an object at the wrong key would exist; `corpus verify` (S7) would flag it.

Alternative: make `record_version` accept an explicit `version_no` and fail on a duplicate. That is cleaner but changes the S2b API and spec; deferred unless the mismatch shows up in practice.

**13. Module layout.**

```
ports/source_connector.py            Candidate, FetchedItem, SourceConnector, SourceError
adapters/dropfolder/{__init__,connector}.py   DropFolderConnector
core/corpus/ingest.py                ingest(), IngestResult, ItemResult, Gate, GateRejection, object_key()
ports/object_store.py                + put_if_absent (abstract)
adapters/localfs/object_store.py     + put_if_absent
adapters/s3/object_store.py          + put_if_absent
config/models.py                     + IngestSettings(landing_dir)
cli/corpus.py                        + ingest command
```

Hashing and key building are small pure functions in `ingest.py` so they can be tested without a store.

**14. Config and CLI.** `IngestSettings(landing_dir: Path = Path("data/landing"))`, frozen, `extra="forbid"`, non-empty, default on `AppSettings.ingest`. `rag corpus ingest` reuses `_registry_path`, builds the store with the existing `build_object_store`, and builds `DropFolderConnector` directly; there is only one connector, so no factory yet. A missing registry prints the same hint as `registry show` and exits 1 without creating the file. Exit codes: 1 for any `failed` file, an unreadable landing directory, a missing or locked registry; `unregistered` and documents-with-no-file do not change the exit code because the drop folder is filled by hand and a partial folder is normal.

**15. Tests.** The `put_if_absent` cases go into the existing shared contract suite so both adapters are covered by the same tests. Crash behaviour is tested by injecting failures: a store wrapper whose `put_if_absent` writes and then raises, and a registry subclass whose `record_version` raises once. Ingest tests run on `LocalFsStore` over `tmp_path` and an in-memory `Registry`; a small number also run on `S3ObjectStore` against the moto server to confirm the same outcomes. The CLI is tested with Typer's runner over temporary directories.

## Risks / Trade-offs

- **Orphan at the next key blocks a changed file.** If a run died after writing `v2` (bytes B) and the file has since changed to C, the next run finds `v2` with different bytes and reports `FAILED`. It will keep failing until the orphan is deleted. → The failure detail names the key and says it has no registry row; deleting it is safe. `corpus verify` (S7) will list such objects. An automatic "skip to the next free key" was considered and rejected because the key number must match `record_version`.
- **Version row recorded but event lost.** A crash between `record_version` and the `stored` event leaves a version with no event; the next run sees it as `unchanged`. → Accepted: versions are the source of truth, events are the audit trail. S7 does not rely on events.
- **Conditional write only tested on moto.** → Stated in the spec and ADR amendment; the adapter surfaces anything but a clean 412 as an error instead of assuming "exists".
- **Hard links need filesystem support.** → Failure surfaces as `ObjectStoreError` with the `OSError`; fine on APFS and ext4.
- **Whole file read into memory and re-hashed every run.** → Fine at 25 PDFs; skipping by size and mtime would be a premature optimisation and could hide in-place edits that keep size and mtime.
- **Exact-name matching is strict.** → Unmatched files are reported by name every run, so a mislabelled file is visible rather than silent.
- **`manifest check --files` and `ingest` read the landing path from different places.** → Known; changing the former is a separate change.

## Migration Plan

No schema change and no data migration: the registry tables and `FetchOutcome` values already exist. Adding an abstract `put_if_absent` to `ObjectStore` breaks any other subclass, but the repository has exactly two and both are updated in this change. `config.yaml` gains an `ingest:` block; old configs without it still load because the section has a default. Rollback is reverting the change; objects and rows already written stay valid under the existing S2 and S2b contracts.

## Open Questions

- Should the drop-folder `Last-Modified` header be included at all, given nothing reads it until S5? Leaning yes, it is one line and exercises the headers field.
- Should `corpus manifest check --files` move to `ingest.landing_dir`? Leaning yes, as a separate small change, so the two commands cannot disagree.
- If the version-number mismatch (decision 12) ever fires, is it time to give `record_version` an explicit `version_no`? Revisit at S7.
