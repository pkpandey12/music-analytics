"""Load a parsed Instagram export into BigQuery ``raw_instagram.*``.

Raw layer contract: values land as STRINGS exactly as the loader emits them
(no casting here — that is dbt's job). Tables are WRITE_TRUNCATE and fully
rebuildable from the loose CSVs kept immutably in the GCS landing zone
(ADR-0011), so a re-run is idempotent. Multi-export history / dedup by
``export_date`` is handled in dbt staging, not here.

Usage:
    uv run --extra gcp python -m ingestion.instagram.load_bq \
        gs://sage-vapid-analytics-landing/raw/instagram/_exports/export_date=2026-09-07/
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from google.cloud import bigquery, storage

from ingestion.instagram.loader import load_export

PROJECT = "sage-vapid-analytics"
DATASET = "raw_instagram"
LOCATION = "europe-west2"


def _localise(source: str) -> tuple[list[Path], str | None]:
    """Return local CSV paths for `source`, downloading them for a gs:// prefix.

    `source` is an export prefix (or a local directory) holding the loose CSVs
    of one export. The export_date is parsed from the GCS path here, because a
    downloaded temp copy no longer carries the partition segment.
    """
    if not source.startswith("gs://"):
        return [Path(source)], None

    bucket_name, _, prefix = source[len("gs://"):].partition("/")
    export_date = next(
        (p.split("=", 1)[1] for p in prefix.split("/") if p.startswith("export_date=")),
        None,
    )
    bucket = storage.Client(project=PROJECT).bucket(bucket_name)
    dest = Path(tempfile.mkdtemp(prefix="instagram_export_"))
    paths = []
    for blob in bucket.list_blobs(prefix=prefix.rstrip("/") + "/"):
        if not blob.name.lower().endswith(".csv"):
            continue
        local = dest / Path(blob.name).name   # original filenames are provenance
        blob.download_to_filename(local)
        paths.append(local)
    if not paths:
        raise SystemExit(f"no CSVs found under {source}")
    print(f"downloaded {len(paths)} CSVs from {source}")
    return paths, export_date


def main(source: str) -> None:
    local, export_date = _localise(source)
    exp = load_export(local, export_date=export_date)
    print(f"parsed export_date={exp.export_date} counts={exp.counts()}")

    client = bigquery.Client(project=PROJECT, location=LOCATION)
    for table, rows in (
        ("posts", exp.posts),
        ("profile_daily", exp.profile_daily),
        ("audience", exp.audience),
    ):
        # Raw contract: every column is STRING (no premature typing — dbt casts).
        columns = sorted({k for r in rows for k in r})
        cfg = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            schema=[bigquery.SchemaField(c, "STRING") for c in columns],
        )
        table_id = f"{PROJECT}.{DATASET}.{table}"
        client.load_table_from_json(rows, table_id, job_config=cfg).result()
        n = client.get_table(table_id).num_rows
        print(f"  loaded {table_id}: {n} rows")


if __name__ == "__main__":
    main(sys.argv[1])
