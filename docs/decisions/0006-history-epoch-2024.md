# ADR-0006: History epoch — royalty data begins 2024-04

**Status:** accepted (2026-07)

## Context

DistroKid royalty history starts at sale month 2024-04, coinciding with a
distributor switch that followed a 3+ year release hiatus. Pre-2024 statements
exist only with the previous distributor.

## Decision

Pre-2024 history is **out of scope** — a deliberate product decision, not a
data gap. The catalog's active/comeback period is fully covered:

- S4A daily timelines: from 2024-01
- DistroKid royalties: from 2024-04
- Snapshot-derived histories (save rates, Apple monthly series): from 2026-08,
  when scheduled capture began (see ADR-0003)

## Consequence

The warehouse documents 2024-04 as the epoch; no second-distributor backfill
path is built. If the analysis need ever changes, old statements remain
downloadable from the previous distributor as a one-off backfill source.
