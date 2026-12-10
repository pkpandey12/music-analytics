# Sage Vapid: music & content analytics

One pandas notebook that reads the raw Instagram and DistroKid exports, cleans them,
answers the questions, and writes a self-contained HTML dashboard to share or present.

```
music_analytics.ipynb   load → clean → checks → Instagram analysis → royalties analysis → dashboard
```

## Run it

```bash
uv run jupyter lab music_analytics.ipynb
```

Or regenerate the dashboard without opening Jupyter:

```bash
uv run jupyter nbconvert --to notebook --execute music_analytics.ipynb --output /tmp/run.ipynb
```

That writes `dashboard.html`: one file with the charts embedded. It opens offline, so you
can email it or present it straight from a browser. It is gitignored because it contains
the data.

## Data

Raw exports stay out of git. The notebook reads the newest `export_date=` folder for each
source:

```
~/music-analytics-exports/
├── instagram/export_date=YYYY-MM-DD/   loose CSVs from Meta's business export (unzipped)
└── distrokid/export_date=YYYY-MM-DD/   "See excruciating detail" download (.csv or .tsv)
```

Set `MUSIC_DATA_DIR` to read from somewhere else. To refresh, drop a new dated folder in
and re-run.

```bash
DEST=~/music-analytics-exports/instagram/export_date=$(date +%F)
mkdir -p "$DEST" && unzip -j -o ~/Downloads/'Music Data-*.zip' '*.csv' -d "$DEST"
```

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
so it was collapsed into this notebook. The pipeline code, dbt models and decision records
(ADRs) are in git history at commit `f782f4a`.
