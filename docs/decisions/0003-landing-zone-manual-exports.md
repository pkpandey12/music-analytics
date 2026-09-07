# ADR-0003: GCS landing zone with manual exports as first-class sources

**Status:** accepted (2026-07)

## Context

Spotify for Artists and Apple Music for Artists have **no artist-accessible
API** (Apple's Music Analytics API is issued to labels/distributors only;
Spotify has never exposed artist analytics and removed further Web API
endpoints in 2026). The alternatives — reverse-engineered session-cookie APIs
(ToS breach, fragile) or paid aggregators (~$140+/month, estimated data) — were
rejected. DistroKid likewise offers downloads, not an API.

## Decision

All data — API pulls and manual exports alike — lands raw and immutable in a
GCS bucket, partitioned by `source/entity/export_date`. Manually exported files
are **first-class sources**: dropped into the landing zone, detected by a
Dagster sensor, schema-validated, and loaded exactly like API data.

## Rationale

- ELT with an immutable raw layer: transformation bugs are recoverable by
  replay; raw files are the audit trail.
- One uniform loading path downstream — a CSV export and an API response are
  indistinguishable past the landing zone.
- Realistic: every enterprise has non-API sources; designing for them honestly
  beats pretending everything is automatable.

## Key mechanics

- **Timeline exports** (S4A audience/per-song) restate full history → each
  export supersedes prior ones; staging selects the latest export per entity.
- **Snapshot exports** (S4A songs/playlists, AM4A city/territory/songs) are
  trailing-window aggregates → export date and window are captured in the path
  (Apple filenames self-document their range); snapshots accumulate to form
  time series.
- **Capture began before the pipeline existed** (monthly export runbook,
  from 2026-08): snapshot history is unrecoverable, so the dataset's start date
  is set by capture discipline, not code readiness.
