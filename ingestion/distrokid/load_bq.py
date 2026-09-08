"""Load the DistroKid royalty export into BigQuery ``raw_distrokid.royalties``.

DistroKid's "SEE EXCRUCIATING DETAIL" download is a clean, quoted CSV: one row
per song x store x country x sale-month, with ISRC on every row. Same raw
contract as the Instagram loader — values land as STRINGS with provenance, and
dbt does the casting. WRITE_TRUNCATE + rebuildable-from-GCS makes re-runs
idempotent; because DistroKid restates full history on every download, the
latest file is always a complete supersede.

Usage:
    uv run --extra gcp python -m ingestion.distrokid.load_bq \
        gs://sage-vapid-analytics-landing/raw/distrokid/_exports/export_date=2026-09-07/royalties.csv
"""
from __future__ import annotations

import csv
import io
import re
import sys
import tempfile
from pathlib import Path

from google.cloud import bigquery, storage

PROJECT = "sage-vapid-analytics"
DATASET = "raw_distrokid"
TABLE = "royalties"
LOCATION = "europe-west2"


def _slug(s: str) -> str:
    s = s.replace("(USD)", "usd")
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def _read_text(source: str) -> tuple[str, str]:
    """Return (csv_text, export_date). Downloads gs:// sources first."""
    if source.startswith("gs://"):
        bucket, _, blob = source[len("gs://"):].partition("/")
        tmp = Path(tempfile.gettempdir()) / Path(blob).name
        storage.Client(project=PROJECT).bucket(bucket).blob(blob).download_to_filename(tmp)
        export_date = next(
            (p.split("=", 1)[1] for p in blob.split("/") if p.startswith("export_date=")),
            "unknown",
        )
        return tmp.read_text(encoding="utf-8-sig"), export_date
    return Path(source).read_text(encoding="utf-8-sig"), "unknown"


def parse(source: str) -> tuple[list[dict], str]:
    text, export_date = _read_text(source)
    rows = list(csv.reader(io.StringIO(text)))
    header = [_slug(h) for h in rows[0]]
    src = Path(source).name
    out = []
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        rec = dict(zip(header, r))
        rec["source_file"] = src
        rec["export_date"] = export_date
        out.append(rec)
    return out, export_date


def main(source: str) -> None:
    records, export_date = parse(source)
    print(f"parsed export_date={export_date} rows={len(records)}")
    client = bigquery.Client(project=PROJECT, location=LOCATION)
    # Raw contract: every column is STRING (no premature typing — dbt casts).
    columns = sorted({k for r in records for k in r})
    cfg = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        schema=[bigquery.SchemaField(c, "STRING") for c in columns],
    )
    table_id = f"{PROJECT}.{DATASET}.{TABLE}"
    client.load_table_from_json(records, table_id, job_config=cfg).result()
    print(f"  loaded {table_id}: {client.get_table(table_id).num_rows} rows")


if __name__ == "__main__":
    main(sys.argv[1])
