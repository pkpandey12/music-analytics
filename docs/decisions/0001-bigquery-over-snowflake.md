# ADR-0001: BigQuery over Snowflake

**Status:** accepted (2026-07)

## Context

The warehouse must hold all pipeline data, run dbt transformations, and serve a
dashboard. Data volume is tiny (KB/day, low thousands of rows/month). Budget is
effectively £0/month. Snowflake and BigQuery are the two dominant warehouse
keywords in UK data engineering job listings.

## Decision

BigQuery, in the `europe-west2` (London) region.

## Rationale

- **Cost structure fits the workload.** BigQuery's free tier (10 GB storage,
  1 TB query/month, no expiry) covers this project's volume ~1000× over.
  Snowflake's credit model means paying for warehouse uptime even at trivial
  volume once the trial ends.
- On-demand, serverless pricing means zero idle infrastructure to manage or pay
  for — no warehouse sizing decisions for a workload that doesn't need them.
- Both are columnar SQL warehouses; skills transfer. The differences that
  matter (billing model, partitioning/clustering syntax) are learnable in days.

## Trade-offs accepted

- Snowflake is marginally more requested in UK listings; the concepts
  demonstrated here (ELT, dbt modelling, partitioning, cost awareness) transfer
  directly, and cost-driven right-sizing is itself a defensible answer.
- GCP is new territory (background is AWS); deliberate choice to demonstrate
  breadth across clouds.
