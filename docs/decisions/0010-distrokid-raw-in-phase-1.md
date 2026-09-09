# ADR-0010: Land DistroKid raw in Phase 1; model it in Phase 4

**Status:** accepted (2026-09) — narrows the Phase 1 scope set by ADR-0008

## Context

ADR-0008 made Instagram the first end-to-end thread and deferred every other
source. While building it, a full DistroKid "SEE EXCRUCIATING DETAIL" royalty
export (1,416 rows, ISRC on every line, history restated to 2024-04) was
already in hand. DistroKid is the authoritative, financial-grade source
(ADR-0005); the export path has no auth surface and the raw layer is
WRITE_TRUNCATE and rebuildable from GCS.

## Decision

1. Add the DistroKid loader now and land `raw_distrokid.royalties` in BigQuery,
   plus declare it as a dbt **source**
   (`dbt/models/staging/distrokid/_distrokid__sources.yml`).
2. Do **not** build DistroKid staging models or royalty marts yet — that work
   (including the `monetization_rate` metric from ADR-0005) stays in Phase 4
   alongside the Spotify/Apple loaders and cross-platform marts.

## Rationale

- Capturing the export while it is in hand costs ~nothing and preserves a
  point-in-time copy; DistroKid restates history, so nothing is lost by
  waiting to model it.
- Phase 1 stays focused on proving the landing → raw → dbt → answer loop on
  one source (Instagram); adding a second staging tree now would dilute that.

## Consequences

- `raw_distrokid.royalties` exists and is queryable, but no `stg_distrokid__*`
  model consumes it until Phase 4 — a dbt source with no downstream model is
  expected, not an oversight.
- `infra/setup_gcp.sh` now creates the `raw_distrokid` dataset.
- The DistroKid loader's parsing path is covered by
  `tests/test_distrokid_loader.py`; the BigQuery load is not (needs creds).
