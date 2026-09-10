"""Tests for the Instagram export loader.

Synthetic fixtures reproduce the two things that make this export awkward — the
mixed UTF-8/UTF-16 encodings and the ``sep=,`` preamble — so the tests run with
no external files. Fixtures are a directory of loose CSVs under an
``export_date=`` prefix, mirroring the landing-zone contract (ADR-0011). A
separate, skippable test asserts the real export's shape when it is present
locally.
"""
import os
from datetime import date
from pathlib import Path

import pytest

from ingestion.instagram.loader import decode_bytes, load_export, normalise_filename


def _utf16_csv(text: str) -> bytes:
    return text.encode("utf-16")  # emits a BOM, like Meta's profile files


def _utf8_bom_csv(text: str) -> bytes:
    return b"\xef\xbb\xbf" + text.encode("utf-8")


def _make_export_dir(tmp_path: Path, partition: str = "export_date=2026-09-07") -> Path:
    """Write one export's loose CSVs into a landing-zone-shaped directory."""
    posts = (
        '"Post ID","Account ID","Account username","Account name","Description",'
        '"Duration (sec)","Publish time","Permalink","Post type","Data comment",'
        '"Date","Views","Reach","Likes","Shares","Follows","Comments","Saves"\n'
        '"1","9","sage","Name","Riding “Chi Chi” 🎸","30","07/29/2026 05:14",'
        '"https://instagram.com/reel/AAA/","IG reel","","Lifetime","1000","500",'
        '"40","2","10","3","5"\n'
    )
    views = 'sep=,\n"Views"\n"Date","Primary"\n"2025-10-01T00:00:00","665"\n'
    audience = (
        'sep=,\n"Instagram followers"\n"IG_ACCOUNT,FOLLOW,UNIQUE_USERS"\n"4406"\n\n'
        '"Instagram followers by top countries"\n"Top countries","Value"\n'
        '"India","56.4%"\n'
    )
    d = tmp_path / partition
    d.mkdir(parents=True)
    (d / "posts.csv").write_bytes(_utf8_bom_csv(posts))
    (d / "Views(1).csv").write_bytes(_utf16_csv(views))
    (d / "Audience.csv").write_bytes(_utf16_csv(audience))
    return d


def test_decode_handles_both_encodings():
    assert decode_bytes(_utf8_bom_csv("héllo")) == "héllo"
    assert decode_bytes(_utf16_csv("héllo")) == "héllo"


@pytest.mark.parametrize("given, expected", [
    ("Views(1).csv", "Views.csv"),
    ("Views (2).csv", "Views.csv"),
    ("Link clicks(1).csv", "Link clicks.csv"),
    ("Views.csv", "Views.csv"),                 # already clean
    ("Audience.csv", "Audience.csv"),
    # Post files carry a date range and an id — nothing parenthesised to strip.
    ("Dec-31-2024_Dec-30-2025_1072081498888763.csv",
     "Dec-31-2024_Dec-30-2025_1072081498888763.csv"),
    # A parenthesised group that is not a trailing duplicate marker stays put.
    ("Report (final).csv", "Report (final).csv"),
    ("Views(1) copy.csv", "Views(1) copy.csv"),
])
def test_duplicate_download_suffix_is_stripped(given, expected):
    assert normalise_filename(given) == expected


def test_export_date_inferred_from_partition_path(tmp_path):
    exp = load_export(_make_export_dir(tmp_path))
    assert exp.export_date == "2026-09-07"


def test_export_date_falls_back_to_today_without_partition(tmp_path):
    exp = load_export(_make_export_dir(tmp_path, partition="ad_hoc_folder"))
    assert exp.export_date == date.today().isoformat()


def test_accepts_an_explicit_list_of_csvs(tmp_path):
    d = _make_export_dir(tmp_path)
    exp = load_export([d / "posts.csv", d / "Audience.csv"])
    assert len(exp.posts) == 1
    assert exp.profile_daily == []          # Views(1).csv was not passed
    assert exp.export_date == "2026-09-07"  # still read off the path


def test_rejects_an_archive(tmp_path):
    with pytest.raises(ValueError, match="ingestion boundary"):
        load_export(tmp_path / "meta_export.zip")


def test_posts_parsed_with_unicode_and_provenance(tmp_path):
    exp = load_export(_make_export_dir(tmp_path))
    assert len(exp.posts) == 1
    p = exp.posts[0]
    assert p["post_type"] == "IG reel"
    assert p["follows"] == "10"
    assert "“Chi Chi” 🎸" in p["caption"]          # unicode survived
    assert p["export_date"] == "2026-09-07"        # provenance stamped
    assert p["source_file"] == "posts.csv"         # original name, not a temp copy


def test_profile_unpivoted_to_tidy(tmp_path):
    exp = load_export(_make_export_dir(tmp_path))
    assert exp.profile_daily == [{
        "date": "2025-10-01", "metric": "views", "value": "665",
        "source_file": "Views.csv", "export_date": "2026-09-07",
    }]


def test_audience_total_and_sections(tmp_path):
    exp = load_export(_make_export_dir(tmp_path))
    total = [a for a in exp.audience if a["section"] == "instagram_followers"]
    assert total == [{
        "section": "instagram_followers", "dimension": "total", "value": "4406",
        "value2": "", "source_file": "Audience.csv", "export_date": "2026-09-07",
    }]
    countries = [a for a in exp.audience if a["section"].endswith("countries")]
    assert countries[0]["dimension"] == "India" and countries[0]["value"] == "56.4%"


REAL_EXPORT = Path(
    os.path.expanduser("~/music-analytics-exports/instagram/export_date=2026-09-07")
)


@pytest.mark.skipif(not REAL_EXPORT.exists(), reason="real export not present")
def test_real_export_shape():
    exp = load_export(REAL_EXPORT)
    c = exp.counts()
    assert c["posts"] == 320
    assert c["profile_daily"] == 2040          # 6 metrics x ~340 days
    # followers total captured as a clean scalar
    assert any(
        a["section"] == "instagram_followers" and a["dimension"] == "total"
        and a["value"].isdigit() for a in exp.audience
    )
