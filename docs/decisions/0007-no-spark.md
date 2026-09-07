# ADR-0007: No distributed compute (right-sizing)

**Status:** accepted (2026-07)

## Context

My production background is PySpark on AWS. This pipeline's total volume is
kilobytes per day; the largest single file observed is ~1,400 rows.

## Decision

No Spark, no distributed processing anywhere in the stack. Ingestion is plain
Python; transformation is SQL in BigQuery via dbt.

## Rationale

Tool choice should follow data shape. At this volume, distributed compute adds
operational surface, cost, and latency while providing nothing — the data fits
in a single process's memory ~10,000× over. BigQuery provides all the
scale-out headroom that could ever be needed here, transparently.

The inverse skill — knowing when *not* to reach for the heavy tool — is part
of what this project demonstrates. Spark remains the right answer where the
data demands it; here, it demonstrably does not.
