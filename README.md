# Sage Vapid: music & content analytics

One pandas notebook that takes the raw Instagram and DistroKid exports for an independent
musician and answers what grows the audience and what pays. Every finding in it is written by
the code from the numbers, so the text stays true when the exports are refreshed, and the last
cell collects them into a summary at the top.

```
music_analytics.ipynb   load → clean → checks → analysis → generated findings
pyproject.toml          pandas, plotly, JupyterLab (locked in uv.lock)
```

## What it answers

1. **Does posting more grow the account?** Weekly views against weekly posts.
2. **What turns viewers into followers?** Follow rate by format, Reel length and day posted,
   plus the posts that brought the most followers.
3. **Where do the royalties come from?** Store types, months, songs and what each streaming
   service pays per unit.
4. **Do the followers and the money come from the same places?** Instagram's follower
   countries joined to DistroKid's royalty countries.

## How it's built

- **Messy exports, read defensively.** One Meta download mixes UTF-8 and UTF-16 files, browsers
  rename re-downloads, and header names are localised. Files are decoded by byte-order mark and
  recognised by their contents, not their names.
- **Checks that fail loudly.** Assertions stop the notebook if an export changes shape, such as
  an owned post missing reach, instead of letting a chart quietly go wrong.
- **Metrics that survive the data.** Most posts win zero or one follower, so medians of
  per-post rates are mostly zero. Groups are compared on pooled follows per 1,000 accounts
  reached, alongside the share of posts that gained any follower, with sample sizes on every bar.
- **Significance without assumptions.** Post metrics are skewed and groups are small, so
  claims are tested with permutation tests, Bonferroni-adjusted where the best of several groups
  was picked.
- **Collabs handled explicitly.** Instagram gives a collab's reach and follows to the primary
  account, so collabs are left out of every follow metric, and the notebook asserts that only
  collabs are missing them. Collaborators' account names are dropped at load.
- **Units are not streams.** DistroKid's quantities mean different things per store (a TikTok
  unit is a use in a video), so units are only added up within a store type; dollars anywhere.

## Run it

Put the exports in dated folders; the newest folder with data in it is used for each source:

```
~/music-analytics-exports/
  instagram/export_date=YYYY-MM-DD/   Meta Business Suite CSVs, as downloaded (zip unpacked)
  distrokid/export_date=YYYY-MM-DD/   DistroKid "excruciating detail" download (.tsv or .csv)
```

Set `MUSIC_DATA_DIR` to read from somewhere else. Then:

```bash
uv sync
```

```bash
uv run jupyter lab music_analytics.ipynb
```

and choose **Run All**. It takes a few seconds. To run it headless as a check:

```bash
uv run jupyter nbconvert --to notebook --execute music_analytics.ipynb --output-dir /tmp
```

## What the numbers depend on

- **Instagram post metrics are lifetime totals** frozen at export time, not daily history, so
  older posts have had longer to collect views. The daily profile files are true per-day values.
- **DistroKid units are royalty-bearing units, not streams.** They come to about half of
  Spotify for Artists' stream count: low-volume tracks earn nothing, some plays are filtered and
  reports arrive 2–3 months late, so recent months look low until later downloads fill them in.
- **Correlation, not cause.** Length, day and volume all move with what a video is about; a
  significant gap says it is unlikely to be chance, not what caused it.

## Privacy

Raw exports never enter the repository (`*.csv` and `*.tsv` are ignored), and the notebook is
committed without executed output, because the output contains the data.

## History

This started as a cloud pipeline: a Cloud Storage landing zone, BigQuery, dbt models, with
Dagster planned. For a few hundred posts and about 1,400 royalty lines that was more machinery
than the questions needed, so it was collapsed into this notebook. The pipeline code, dbt models
and the architecture decision records are in git history at commit `f782f4a`.
