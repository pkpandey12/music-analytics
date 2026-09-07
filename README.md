# Music Analytics Pipeline

An end-to-end analytics platform for my own music streaming and content data
(artist: Sage Vapid), built to answer real questions — which songs, markets, and
content strategies are actually working — on a modern data engineering stack.

**Stack:** Dagster · BigQuery · dbt · GCS · GitHub Actions

## Architecture

```mermaid
flowchart LR
    subgraph sources[Sources]
        yt[YouTube Analytics API]
        ig[Instagram Graph API]
        sp[Spotify Web API - public]
        s4a[Spotify for Artists CSV exports]
        am4a[Apple Music for Artists CSV exports]
        dk[DistroKid royalty TSV]
    end

    subgraph landing[GCS Landing Zone]
        gcs[(raw files, immutable,\npartitioned by source/export_date)]
    end

    subgraph warehouse[BigQuery]
        raw[(raw datasets)]
        staging[(dbt staging)]
        marts[(dbt marts)]
    end

    yt -->|Dagster scheduled assets| gcs
    ig -->|Dagster scheduled assets| gcs
    sp -->|Dagster scheduled assets| gcs
    s4a -->|manual monthly export| gcs
    am4a -->|manual monthly export| gcs
    dk -->|manual monthly export| gcs
    gcs --> raw --> staging --> marts --> dash[Looker Studio]
```

Dagster orchestrates everything: schedules for API ingestion, a GCS **sensor**
that triggers loads when manual exports land, and `dagster-dbt` so every dbt
model appears in the same lineage graph as the ingestion assets.

## Source strategy: two tiers

A core finding of source discovery (see [ADR-0005](docs/decisions/0005-two-tier-sources.md)):

| Tier | Sources | Properties |
|---|---|---|
| **Authoritative, lagged** | DistroKid royalty reports | Financial-grade, song × store × country × month, ~2–3 month lag, history restates |
| **Fast, shallow** | S4A / AM4A exports, YouTube & Instagram APIs | Same-day engagement signals (saves, followers, Shazams, retention), platform-siloed |

Reconciling the two revealed that DistroKid quantities are **royalty-bearing
units, not streams** (~48% of dashboard streams, due to Spotify's 1,000-stream
monetization threshold, fraud filtering, and lag) — so *monetization rate* is
itself a first-class metric in the marts.

## Repository layout

```
infra/           GCP setup (documented, reproducible shell script)
ingestion/       Python API clients + landing-zone loaders   (phase 1)
dbt/             dbt project: staging, marts, tests          (phase 2)
orchestration/   Dagster definitions                         (phase 3)
docs/decisions/  Architecture Decision Records
```

Raw data never lives in this repo. Manual exports accumulate in a local dated
folder (mirroring the GCS landing zone) per the monthly export runbook.

## Decisions

Every significant choice is recorded as an ADR in
[`docs/decisions/`](docs/decisions/) — what was decided, what was rejected, and
why. Start with [ADR-0001](docs/decisions/0001-bigquery-over-snowflake.md).

## Scope

Royalty history begins **2024-04** (distributor switch after a multi-year
hiatus; earlier history is deliberately out of scope — see
[ADR-0006](docs/decisions/0006-history-epoch-2024.md)). Snapshot-based
histories (save rates, Apple monthly series) begin August 2026, when scheduled
capture started.

## Data capture cadence

Manual sources are captured **quarterly / whenever convenient**, not on a strict
monthly ritual (see [ADR-0009](docs/decisions/0009-manual-cadence-quarterly.md)).
Sources that restate full history (DistroKid, S4A/Apple timelines, Instagram
re-exports) lose nothing from irregular capture; only S4A songs/playlists
snapshots decay, and coarse resolution there is accepted.

## Status

- [x] Phase 0 — source discovery, architecture, repo foundations
- [ ] **Phase 1 — Instagram end-to-end (export → GCS → BigQuery raw → dbt → first answer)** *(in progress)*
  - [x] Loader: mixed-encoding (UTF-8/UTF-16) parser, tidy output, tested
  - [ ] GCP stood up (blocked on auth + billing) → BigQuery `raw_instagram.*`
  - [ ] dbt staging + `fct_instagram_post_performance` mart + tests
- [ ] Phase 2 — YouTube ingestion (API → retention curves)
- [ ] Phase 3 — Dagster orchestration + CI
- [ ] Phase 4 — Spotify/Apple/DistroKid loaders + cross-platform marts
- [ ] Phase 5 — dashboard; Reel-transcript sub-pipeline (yt-dlp + Whisper); IG Graph API snapshots
