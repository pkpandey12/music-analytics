"""Load a parsed Instagram export into BigQuery ``raw_instagram.*``.

Raw layer contract: values land as STRINGS exactly as the loader emits them
(no casting here — that is dbt's job). Tables are WRITE_TRUNCATE and fully
rebuildable from the immutable zip archives kept in GCS, so a re-run is
idempotent. Multi-export history / dedup by ``export_date`` is handled in dbt
staging, not here.

Usage:
    uv run --extra gcp python -m ingestion.instagram.load_bq \
        gs://sage-vapid-analytics-landing/raw/instagram/_exports/export_date=2026-09-07/meta_export.zip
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


def _localise(source: str) -> tuple[str, str | None]:
    """Return a local path for `source`, downloading it if it is a gs:// URI.

    Also returns an export_date parsed from the GCS path when present, since a
    downloaded temp file loses the original name.
    """
    if not source.startswith("gs://"):
        return source, None
    bucket_name, _, blob_name = source[len("gs://"):].partition("/")
    tmp = Path(tempfile.gettempdir()) / Path(blob_name).name
    storage.Client(project=PROJECT).bucket(bucket_name).blob(blob_name).download_to_filename(tmp)
    export_date = None
    for part in blob_name.split("/"):
        if part.startswith("export_date="):
            export_date = part.split("=", 1)[1]
    return str(tmp), export_date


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
