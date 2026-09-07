# ADR-0002: Dagster over Airflow

**Status:** accepted (2026-07)

## Context

The pipeline needs scheduled API ingestion, event-driven loading of manually
exported files, and orchestration of dbt models — with lineage visible across
all three. Airflow appears in more UK job listings; Dagster has a more modern
development model.

## Decision

Dagster.

## Rationale

- **Asset-based model fits the problem.** The pipeline is naturally a graph of
  data assets (raw tables → staging → marts), not a sequence of tasks.
  Software-defined assets make freshness and lineage first-class.
- **Sensors** solve the manual-export problem elegantly: a sensor watches the
  GCS landing zone and triggers loads when a monthly export lands. In Airflow
  this is an awkward fit (externally triggered DAGs or wasteful poll-DAGs).
- **`dagster-dbt`** renders every dbt model as an asset in the same dependency
  graph as Python ingestion — one lineage view from API to dashboard.
- Dramatically lighter local development (`dagster dev`) than running Airflow's
  scheduler + metadata DB, which matters for a solo laptop-first project.

## Trade-offs accepted

- Fewer UK listings name Dagster than Airflow. Orchestration concepts
  (scheduling, retries, backfills, idempotency, dependencies) transfer; the
  interview story is understanding those concepts, not one tool's syntax.

## Deployment note

Runs locally at first (see runbook): all sources either restate history or
support date-range backfill, so a missed schedule self-heals — recovery
semantics make laptop-hosted scheduling acceptable. Everything is written to be
deployable (config via env vars) so promotion to a VM/Dagster+ is incremental.
