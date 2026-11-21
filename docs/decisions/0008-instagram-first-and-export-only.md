# ADR-0008: Instagram is the first end-to-end thread; export-only ingestion

**Status:** accepted (2026-09)

## Context

Phase 1 was originally YouTube (richest API, real retention). But the Instagram
Meta-for-Business export is already in hand, covers content since 2025-10-01
(320 posts, ~250+ Reels), needs no API to begin, and is the most personally
motivating source. Instagram post-level metrics in the export are **lifetime
cumulative** (one frozen value per post) — no per-post daily curve.

## Decision

1. Instagram becomes the **first end-to-end thread** (landing → raw → dbt →
   first answer). YouTube moves to a later phase.
2. Ingest **export-only**, accepting lifetime-cumulative post metrics. No
   Instagram Graph API client for now.

> **Update (2026-11):** "YouTube moves to a later phase" is superseded by
> [ADR-0013](0013-decommission-youtube-phase.md) — the YouTube phase is
> decommissioned outright, not deferred.

## Rationale

- Building the first thread on data already in hand gets a working
  landing→mart→answer pipeline fastest, and every pattern it establishes
  (GCS layout, encoding handling, dbt project, tests) is reused by later
  sources.
- The stated goal is correlating **content subject** with performance — a
  per-post *total* is sufficient for that; velocity/decay is not required.
- The export path has zero auth surface and no rate limits, so iteration is
  fast.

## Trade-offs accepted

- Lifetime metrics can't show how a Reel performed *over time*. If velocity
  questions arise, an Instagram Graph API snapshotter is a documented later
  enhancement (see roadmap) — the account is Business/Creator, so the API is
  available.
- Re-exports refresh the frozen numbers; per the cadence decision (ADR-0009)
  this is a whenever-convenient action, not a scheduled ritual.

## Consequence / data-quality note

The export mixes encodings in one download — post files are UTF-8-BOM, profile
and audience files are UTF-16LE with a `sep=,` preamble. The loader detects
encoding per file from the BOM; this is covered by tests
(`tests/test_instagram_loader.py`).

## Amendment (2026-09)

This ADR originally described the landing artifact as an immutable **zip
archive**. That was an artifact of how the first export travelled (Drive zipped
the folder on download), not of the source. Superseded by
[ADR-0011](0011-landing-zone-file-contract.md): the landing zone stores the
loose CSVs Meta actually produces, under one `export_date=` prefix per export.
