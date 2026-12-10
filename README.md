# Sage Vapid: music & content analytics

Exports are uploaded to a Cloud Storage bucket. One pandas notebook pulls the newest
export of each source, cleans it, answers the questions, and writes a self-contained
HTML dashboard to share or present.

```
upload.sh               export download → local copy + gs://sage-vapid-analytics-landing
music_analytics.ipynb   sync from bucket → clean → checks → analysis → dashboard.html
```

## Setup (once)

```bash
gcloud auth login                         # the notebook and upload.sh use your gcloud login
uv sync
```

## 1. Upload a new export

Download the export, then:

```bash
./upload.sh instagram ~/Downloads/'Music Data-2026-12-10.zip'
```

```bash
./upload.sh distrokid ~/Downloads/DistroKid_1765000000000.tsv
```

It accepts a `.zip` (unpacked first, so the bucket holds only the loose files the source
produced), `.csv`/`.tsv` files, or a folder. The export date defaults to today; pass
`--date YYYY-MM-DD` to set it. Files land in both places:

```
gs://sage-vapid-analytics-landing/raw/<source>/_exports/export_date=YYYY-MM-DD/   source of truth
~/music-analytics-exports/<source>/export_date=YYYY-MM-DD/                        local copy
```

Re-running for the same date overwrites same-named files. DistroKid restates full
history in every download and Instagram post metrics are lifetime totals, so the newest
export of each source is all the notebook needs.

## 2. Refresh the analysis

```bash
uv run jupyter lab music_analytics.ipynb
```

Or regenerate the dashboard without opening Jupyter:

```bash
uv run jupyter nbconvert --to notebook --execute music_analytics.ipynb --output /tmp/run.ipynb
```

The notebook syncs the newest `export_date=` of each source from the bucket into the
local folder (only changed files download), then reads from there. If the bucket can't
be reached, for example when `gcloud` isn't signed in, it prints a warning and uses
whatever is already local.

`dashboard.html` is one file with the charts embedded. It opens offline, so you can email
it or present it straight from a browser. It is gitignored because it contains the data.

| Environment variable | Default | Use |
|---|---|---|
| `MUSIC_DATA_SOURCE` | `gcs` | `local` skips the bucket entirely |
| `MUSIC_BUCKET` | `gs://sage-vapid-analytics-landing` | another bucket |
| `MUSIC_DATA_DIR` | `~/music-analytics-exports` | another local folder |
| `MUSIC_DASHBOARD` | `dashboard.html` | where the dashboard is written |

## What it covers

**Instagram:** daily profile trend, top posts by follow rate and by views, follow rate by
Reel length, format and weekday, own posts vs collabs, and follower geography and age.

**Royalties:** dollars by month and store, by song, by store type and by country, plus
what each streaming service pays per 1,000 units.

## Things the numbers depend on

- **Instagram post metrics are lifetime totals** frozen at export time, not daily history.
- **Collabs** (another account is primary) have views and engagement but no reach or
  follows. They are excluded from every follow-rate figure, and the notebook asserts that
  only collabs are missing these.
- **DistroKid quantities are royalty-bearing units, not streams.** They come to about half
  of Spotify for Artists' stream count: low-volume tracks earn nothing, plays get filtered,
  and reports arrive 2–3 months late. That lag makes recent months look low.
- **Units only add up within a store type.** A TikTok or Facebook "unit" is a use in a
  video. Dollars can be summed across everything.

## History

This started as a cloud pipeline (GCS → BigQuery → dbt, with Dagster planned). For a few
hundred posts and ~1,400 royalty lines that was more machinery than the questions needed,
so it was collapsed to the bucket plus this notebook. The BigQuery tables
(`raw_instagram.*`, `raw_distrokid.royalties`, the dbt `staging`/`marts` datasets) are no
longer read or written and can be deleted. The pipeline code, dbt models and decision
records (ADRs) are in git history at commit `f782f4a`.
