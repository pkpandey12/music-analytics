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
        dk[DistroKid royalty CSV]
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
    s4a -->|manual quarterly export| gcs
    am4a -->|manual quarterly export| gcs
    dk -->|manual quarterly export| gcs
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
ingestion/       landing-zone loaders (Instagram, DistroKid) (phase 1)
dbt/             dbt project: staging, marts, tests          (phase 1)
orchestration/   Dagster definitions                         (phase 3)
docs/decisions/  Architecture Decision Records
```

Raw data never lives in this repo. Manual exports accumulate in a local dated
folder (mirroring the GCS landing zone), captured quarterly / whenever
convenient ([ADR-0009](docs/decisions/0009-manual-cadence-quarterly.md)).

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

- [x] **Phase 0 — source discovery, architecture, repo foundations**
- [x] **Phase 1 — Instagram end-to-end (export → GCS → BigQuery raw → dbt → first answer)**
  - [x] Instagram loader: mixed-encoding (UTF-8/UTF-16) parser, tidy output, tested
  - [x] GCP foundation live (`infra/setup_gcp.sh`) — project, landing bucket,
        BigQuery datasets, £5 budget alert
  - [x] Instagram export → GCS → `raw_instagram.*`
  - [x] dbt staging + `fct_instagram_post_performance` mart + schema tests
  - [x] DistroKid royalty loader → `raw_distrokid.royalties` (1,416 rows),
        declared as a dbt source (see [ADR-0010](docs/decisions/0010-distrokid-raw-in-phase-1.md))
### Next — landing-zone refactor (do before adding more export sources)

`raw/instagram/_exports/.../meta_export.zip` is an **accident of transport**:
the files arrived Drive → local → GCS and got zipped in transit. Meta's real
export is loose CSVs, so the landing artifact should be those CSVs, not the
archive. Plan:

- [ ] Land the **unpacked CSVs** under `raw/instagram/_exports/export_date=YYYY-MM-DD/`,
      matching the DistroKid layout. Unzip at the ingestion boundary (runbook
      step now; a Dagster op in Phase 3) — never inside the loader.
- [ ] `ingestion/instagram/load_bq.py`: iterate blobs under the export prefix
      instead of downloading one zip.
- [ ] `ingestion/instagram/loader.py`: keep the per-file encoding detection and
      content-based classification (real Meta quirks); make a directory / GCS
      prefix the primary input, not a zip member stream.
- [ ] `tests/test_instagram_loader.py`: fixtures build a CSV directory rather
      than a zip.
- [ ] Re-land the current export unpacked; supersede the "immutable zip
      archives" note in [ADR-0008](docs/decisions/0008-instagram-first-and-export-only.md)
      with a new ADR on the landing-zone contract (loose files, original names,
      one prefix per export).

- [ ] Phase 2 — YouTube ingestion (API → retention curves)
- [ ] Phase 3 — Dagster orchestration + CI
- [ ] Phase 4 — DistroKid dbt staging + royalty/monetization marts;
      Spotify/Apple loaders; cross-platform marts
- [ ] Phase 5 — dashboard; Reel-transcript sub-pipeline (yt-dlp + Whisper); IG Graph API snapshots
