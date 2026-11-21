# Music Analytics Pipeline

An end-to-end analytics platform for my own music streaming and content data
(artist: Sage Vapid), built to answer real questions — which songs, markets, and
content strategies are actually working — on a modern data engineering stack.

**Stack:** Dagster · BigQuery · dbt · GCS · GitHub Actions

## Architecture

```mermaid
flowchart LR
    subgraph sources[Sources]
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
| **Fast, shallow** | S4A / AM4A exports, Instagram export | Same-day engagement signals (saves, followers, Shazams), platform-siloed |

Reconciling the two revealed that DistroKid quantities are **royalty-bearing
units, not streams** (~48% of dashboard streams, due to Spotify's 1,000-stream
monetization threshold, fraud filtering, and lag) — so *monetization rate* is
itself a first-class metric in the marts.

## Repository layout

```
infra/           GCP setup (documented, reproducible shell script)
ingestion/       landing-zone loaders (Instagram, DistroKid) (phase 1)
dbt/             dbt project: staging, marts, tests          (phase 1)
notebooks/       read-only exploration against the marts
orchestration/   Dagster definitions                         (phase 3)
docs/decisions/  Architecture Decision Records
```

## Exploring the data

`notebooks/explore.ipynb` is a read-only scratchpad over the BigQuery marts —
warehouse inventory, the follow-rate leaderboard, format and Reel-length
comparisons, and the profile trend. It never writes; anything worth keeping gets
promoted into a dbt model.

```bash
gcloud auth application-default login   # once
uv run --extra gcp --extra explore jupyter lab notebooks/explore.ipynb
```

Raw data never lives in this repo. Manual exports accumulate in a local dated
folder (mirroring the GCS landing zone), captured quarterly / whenever
convenient ([ADR-0009](docs/decisions/0009-manual-cadence-quarterly.md)).

## Manual export runbook

The landing zone holds the **loose files the source produced**, one prefix per
export ([ADR-0011](docs/decisions/0011-landing-zone-file-contract.md)). Any
archive is an artifact of the download UI and is unpacked here, at the ingestion
boundary — never inside a loader (a Dagster op will do this in Phase 3).

```bash
DEST=~/music-analytics-exports/instagram/export_date=2026-09-07
mkdir -p "$DEST" && unzip -j -o ~/Downloads/'Music Data-*.zip' '*.csv' -d "$DEST"
gsutil -m cp "$DEST"/*.csv gs://sage-vapid-analytics-landing/raw/instagram/_exports/export_date=2026-09-07/
uv run --extra gcp python -m ingestion.instagram.load_bq gs://sage-vapid-analytics-landing/raw/instagram/_exports/export_date=2026-09-07/
```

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
  - [x] Landing-zone refactor: loose original files, one `export_date=` prefix
        per export ([ADR-0011](docs/decisions/0011-landing-zone-file-contract.md)) —
        the zip was an accident of transport, so archives are now unpacked at
        the ingestion boundary and the loader takes a directory of CSVs
  - [x] Collab posts modelled explicitly (`is_collab`, `has_audience_metrics`,
        `engagement_per_view_pct`) — 27 of 320 posts belong to another primary
        account and carry no reach or follows
        ([ADR-0012](docs/decisions/0012-collab-posts-lack-audience-metrics.md))
  - [x] Filenames normalised: `Views(1).csv` → `Views.csv`. The `(1)` is a
        browser duplicate-download suffix, not Meta's name, and left alone it
        splits one logical source across `Views.csv`/`Views(1).csv`/`Views(2).csv`
        as re-exports accumulate.
- [ ] **Next — collaborator backfill** (see the plan below)
- [~] ~~Phase 2 — YouTube ingestion~~ — **decommissioned**, views too low for a
      retention pipeline to change any decision
      ([ADR-0013](docs/decisions/0013-decommission-youtube-phase.md)). Phases
      3–5 keep their numbers; existing ADRs reference them by number.
- [ ] Phase 3 — Dagster orchestration + CI
- [ ] Phase 4 — DistroKid dbt staging + royalty/monetization marts;
      Spotify/Apple loaders; cross-platform marts
- [ ] Phase 5 — dashboard; Reel-transcript sub-pipeline (yt-dlp + Whisper); IG Graph API snapshots

---

## Next: collaborator backfill

27 posts have no `reach` and no `follows` because another account is primary
([ADR-0012](docs/decisions/0012-collab-posts-lack-audience-metrics.md)). One
collaborator has shared their own Meta export, which can close the gap. This is
a **deliberately ad-hoc, low-ceremony path**: collaborators sharing raw exports
is expected to be rare, so the goal is a mechanism that works and is honest
about its own limits, not a general framework. If it ever needs to run
repeatedly, that is the point to design for it properly.

### Design constraint: no collaborator names in the schema

No handle appears in a dataset, table, or column name. A collaborator is a
**row**, identified by a `collaborator` column and a path partition, so adding a
second one is a config line and a file drop — never a migration.

### 1. Ingest — `raw_instagram_collab.*`

**Landing layout** (mirrors ADR-0011: loose original files, one prefix per
export, `(n)` suffixes normalised):

```
raw/instagram_collab/_exports/collaborator=<handle>/export_date=YYYY-MM-DD/<file>.csv
```

**Registry.** A dbt seed, `seeds/collaborators.csv`, is the list of known
collaborators — `collaborator`, `display_name`, `first_shared_date`, `notes`.
Joining through the seed keeps handles out of model logic and makes "who have we
got data from" a query rather than a grep.

**Loader.** `ingestion/instagram_collab/load_bq.py`, reusing
`ingestion.instagram.loader` unchanged — the collaborator files are byte-for-byte
the same format (UTF-16LE, `sep=,` preamble, same title/`Date,Primary` shape), so
the parser and its tests already cover them. The loader adds only: stamp
`collaborator`, and delete-then-append that collaborator's rows so a re-run is
idempotent without truncating everyone else.

**Scope.** Only the files a collaborator actually shares. `Follows`, `Visits`,
`Link clicks` and `Audience` are about their account and their audience, not the
shared posts, so they are out of scope even when present.

| Table | Grain | From |
|---|---|---|
| `raw_instagram_collab.posts` | post × collaborator | their post-level CSV |
| `raw_instagram_collab.profile_daily` | date × metric × collaborator | `Views`/`Reach`/`Interactions` |

### 2. Join and enrich

Two sources, two very different joins. Keeping them apart is the whole point:
one is ground truth, the other is context.

**a. Post-level → exact backfill.** An Instagram post id is global: a collab
carries the *same* `post_id` on both accounts, and our export already lists all
27 with their id and permalink. So the join is exact on `post_id`, with
`permalink` as a verification key rather than a fallback — if the two ever
disagree, that is a finding, not something to silently coalesce.

- `stg_instagram_collab__posts` — typed, same shape as `stg_instagram__posts`.
- `fct_instagram_post_performance` gains `reach`/`follows` for the 27 via
  `coalesce(own, collab)`, plus **`metrics_source`** (`'own'` / `'collaborator'`)
  so an enriched row is never mistaken for a first-party one.
- `has_audience_metrics` then becomes true for all 320, and the existing
  singular test keeps its teeth: it asserts blanks occur *only* on collabs.
- A new test asserts every backfilled post matched on both `post_id` **and**
  `permalink`.

**b. Profile-daily → time resolution, not backfill.** These are account-level
daily totals with no post id. They **cannot** attribute reach to a post, and
must not be used to. What they do give is something our own data does not have
at all: our post metrics are lifetime-cumulative and frozen (ADR-0008), so we
have no per-day curve for anything. Their daily series is the only time-resolved
view of the collab window we will ever get.

Concretely, in their series the 2025-11-13 viral collab is visible decaying over
the following seven weeks — 485k views on the day, then 168k, 58k, 45k, 26k on
subsequent collab days. That decay shape is genuinely new information.

- `fct_collab_daily_activity` — date × collaborator × metric, joined to a
  `posted_collab_today` flag, for baseline-vs-spike comparison.
- Naming rule: anything derived here is prefixed `est_` and documented as an
  estimate. Profile reach is deduplicated across posts and mixes in their
  non-collab posting, so excess-over-baseline is a lower bound, not a
  measurement.

### Known gaps to settle during implementation

- **Metric naming.** Their `Interactions.csv` is titled `Content interactions`,
  which slugs to `content_interactions` — the same slug our own file produces.
  Verified as consistent, but worth an assertion rather than an assumption.
- **Window mismatch.** Their series covers 2025-08-30 → 2025-12-31 (124 days);
  ours starts 2025-10-01. Roughly five weeks of their data has no counterpart on
  our side. Fine for their-side analysis, wrong for any side-by-side chart.
- **One double-post day.** 2025-11-08 has two collab posts, so nothing daily can
  be attributed to a single post on that date.
- **Consent.** Their data is shared for this purpose. It stays in the private
  bucket, and nothing collaborator-identifying belongs in a published dashboard
  without asking first.
