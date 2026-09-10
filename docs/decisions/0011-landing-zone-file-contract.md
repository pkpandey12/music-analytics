# ADR-0011: Landing zone stores loose original files, one prefix per export

**Status:** accepted (2026-09) — supersedes the "immutable zip archives" note in
[ADR-0008](0008-instagram-first-and-export-only.md)

## Context

The first Instagram export reached GCS as
`raw/instagram/_exports/export_date=2026-09-07/meta_export.zip`. That zip was an
**accident of transport**, not a property of the source: Meta produces loose
CSVs, Google Drive zipped the folder on download, and the archive survived all
the way into the landing zone. The loader grew a `zipfile` branch to compensate.

Encoding the transport into the raw layer is a real cost. It made the archive —
not the file Meta emitted — the audit artifact, hid the original filenames
behind a container, forced the loader to know a packaging format, and would have
diverged Instagram from DistroKid, which already lands a plain CSV.

## Decision

The landing zone stores **the files the source actually produced**, loose, under
one prefix per export:

```
raw/<source>/_exports/export_date=YYYY-MM-DD/<original filename>
```

Concretely:

- **Loose files, never archives.** Unpacking happens at the ingestion boundary —
  a runbook step today, a Dagster op in Phase 3 — never inside a loader. Loaders
  reject an archive rather than quietly handling one.
- **Original filenames are preserved**, including Meta's `Views(1).csv` duplicate
  suffixes and date-range-plus-asset-id post filenames. They carry provenance and
  are stamped onto every record as `source_file`.
- **`export_date=` is the only path-borne metadata.** Loaders read the export
  date off the partition segment; they no longer parse dates out of filenames.
- **The prefix is the unit of an export.** A loader is pointed at a prefix and
  consumes every CSV under it; classification stays content-based.

## Rationale

- The raw layer's job is to be a faithful, replayable record of what the source
  gave us. A zip is a decision made by a download UI, not by the source.
- One uniform shape across sources: Instagram and DistroKid now land
  identically, and a future source needs no new loader plumbing.
- Loaders shrink to parsing. Transport concerns (unpack, download, list a
  prefix) sit at the boundary where orchestration already lives.
- Prefix-oriented ingestion is what a Dagster GCS sensor wants anyway — it
  watches a prefix, not a single object.

## Trade-offs accepted

- More objects in the bucket (9 CSVs instead of 1 zip per Instagram export) and
  no compression. At ~226 KiB per export this is free; storage cost was never
  the constraint.
- Partial-upload risk: a prefix can be observed mid-copy in a way a single-object
  write cannot. Acceptable while landing is a manual `gsutil -m cp`; Phase 3's
  sensor should key on a completion marker rather than object arrival.

## Consequences

- `ingestion/instagram/loader.py` takes a directory or an explicit list of CSVs;
  the `zipfile` branch is gone.
- `ingestion/instagram/load_bq.py` lists and downloads the blobs under an export
  prefix instead of fetching one object.
- Manual exports are unpacked locally into
  `~/music-analytics-exports/<source>/export_date=YYYY-MM-DD/`, which mirrors the
  bucket layout, and are copied up from there.
- The 2026-09-07 Instagram export was re-landed unpacked and reloaded; raw and
  mart row counts are unchanged (320 posts, 2,040 profile rows, 27 audience).
