# Sage Vapid: music & content analytics

One pandas notebook that takes the raw Instagram and DistroKid exports for an independent
musician and answers what grows the audience and what pays. Every finding in it is written by
the code from the numbers, so the text stays true when the exports are refreshed, and the last
cell collects them into a summary at the top.

It began as a cloud data pipeline and was cut back to this on purpose: see
[From pipeline to notebook](#from-pipeline-to-notebook).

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

## From pipeline to notebook

This project started as an end-to-end data platform and was deliberately cut back to one
notebook. The reasoning behind each step is in the architecture decision records (ADRs 0001–0013),
which sit in git history with the pipeline code at commit
[`f782f4a`](https://github.com/pkpandey12/music-analytics/tree/f782f4a/docs/decisions).

### Why it was built as a pipeline

The goal was to find out which songs, markets and content were working, and to do it on a
production-style data stack. The design assumed many sources, several of them arriving
continuously:

| Source | Planned route in |
|---|---|
| Instagram | Graph API, on a schedule |
| YouTube | API with per-video retention curves (the original first phase) |
| Spotify | public Web API, on a schedule |
| Spotify for Artists, Apple Music for Artists, DistroKid | CSV exports, downloaded monthly |

For data shaped like that, each piece of the stack had a job:

- **Cloud Storage landing zone.** Raw files kept immutable and partitioned by export date, so a
  transformation bug could be fixed by replaying the raw layer, and a hand-downloaded CSV could
  travel the same path as an API response (ADR-0003).
- **BigQuery.** A serverless warehouse whose free tier covered the expected volume about
  1,000 times over, with nothing to run between queries (ADR-0001).
- **dbt.** Staging and mart models with schema tests, so cleaning rules lived in one tested place.
- **Dagster (planned).** Schedules for the API pulls, a sensor that loads a manual export as soon
  as it lands, and dbt models in the same lineage graph as ingestion (ADR-0002).

The foundation and the first source were built: the GCP project, Instagram and DistroKid loaders
with tests, dbt staging models, a post-performance mart, and thirteen ADRs.

### Why it was rolled back

Source discovery removed the automated half of the design, one decision at a time:

- Spotify for Artists and Apple Music for Artists have no API open to artists, and DistroKid
  offers downloads only (ADR-0003).
- Instagram was taken export-only: the export was already in hand and answered the questions
  without an API client (ADR-0008).
- YouTube was dropped because view counts were too low for retention curves to change any
  decision (ADR-0013).
- A monthly export ritual proved unsustainable. The sources that matter restate their full
  history in every download, so exporting every few months loses nothing (ADR-0009).

That left every source as a file downloaded by hand a few times a year, adding up to a few hundred
posts and about 1,400 royalty lines. At that size the infrastructure stopped earning its keep:

- **Nothing left to orchestrate.** With no APIs and no schedule, Dagster's schedules and sensors
  would have had nothing to do.
- **The data fits in memory thousands of times over.** ADR-0007 had already ruled out Spark on
  the grounds that tool choice should follow data shape. The same argument applies to a warehouse.
- **Every refresh cost more than the analysis.** Upload, load job, dbt run and query, plus a cloud
  project and credentials to keep working, and each new question meant a new model. The notebook
  reads the new files and reruns everything in seconds.
- **The value was in the logic, not the infrastructure.** The encoding-aware parser,
  content-based file recognition, the collab rule, the units-not-streams rule and the dbt tests
  all moved into the notebook intact, the tests as assertions.

An intermediate version kept the Cloud Storage bucket as the store of record for exports. That
went too: there is one user, and a local dated folder holds the same files.

### What would justify bringing it back

- **Data that decays unless it is captured on a schedule**, such as Instagram Graph API snapshots
  to turn lifetime totals into per-post growth curves, or Spotify for Artists playlist snapshots.
- **Other people relying on the numbers**, which calls for scheduled refreshes, lineage and a
  shared dashboard.
- **Volume that outgrows a single process.**
