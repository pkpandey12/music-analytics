"""Tests for the DistroKid royalty loader's pure parsing path.

DistroKid's "SEE EXCRUCIATING DETAIL" download is a clean quoted CSV, so the
loader's only real work is header-slugging, blank-row skipping, and stamping
provenance (``source_file``, ``export_date``). The BigQuery load itself needs
credentials and is not covered here.
"""
from ingestion.distrokid.load_bq import _slug, parse


def _write_csv(tmp_path, body: str) -> str:
    p = tmp_path / "royalties.csv"
    p.write_text(body, encoding="utf-8-sig")   # DistroKid ships a UTF-8 BOM
    return str(p)


def test_slug_normalises_headers():
    assert _slug("Sale Month") == "sale_month"
    assert _slug("Earnings (USD)") == "earnings_usd"
    assert _slug("Country of sale") == "country_of_sale"


def test_parse_stamps_provenance_and_skips_blank_rows(tmp_path):
    src = _write_csv(tmp_path, (
        '"Sale Month","Store","ISRC","Title","Quantity","Earnings (USD)"\n'
        '"2026-04","Spotify","QZK6P2512345","Chi Chi","1200","4.812"\n'
        '\n'
        '"2026-04","Apple Music","QZK6P2512345","Chi Chi","44","0.377"\n'
    ))
    rows, export_date = parse(src)

    assert export_date == "unknown"          # a local path carries no export_date=
    assert len(rows) == 2                    # blank line dropped
    assert rows[0] == {
        "sale_month": "2026-04", "store": "Spotify", "isrc": "QZK6P2512345",
        "title": "Chi Chi", "quantity": "1200", "earnings_usd": "4.812",
        "source_file": "royalties.csv", "export_date": "unknown",
    }
    # raw contract: every value stays a string — dbt owns typing
    assert all(isinstance(v, str) for v in rows[1].values())
