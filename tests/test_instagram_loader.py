"""Tests for the Instagram export loader.

Synthetic fixtures reproduce the two things that make this export awkward — the
mixed UTF-8/UTF-16 encodings and the ``sep=,`` preamble — so the tests run with
no external files. A separate, sk-ippable test asserts the real export's shape
when it is present locally.
"""
import io
import os
import zipfile
from pathlib import Path

import pytest

from ingestion.instagram.loader import decode_bytes, load_export


def _utf16_csv(text: str) -> bytes:
    return text.encode("utf-16")  # emits a BOM, like Meta's profile files


def _utf8_bom_csv(text: str) -> bytes:
    return b"\xef\xbb\xbf" + text.encode("utf-8")


def _make_zip(tmp_path: Path) -> Path:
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
    zpath = tmp_path / "Music Data-20260907T100103Z-1-001.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("Music Data/posts.csv", _utf8_bom_csv(posts))
        zf.writestr("Music Data/Views(1).csv", _utf16_csv(views))
        zf.writestr("Music Data/Audience.csv", _utf16_csv(audience))
    return zpath


def test_decode_handles_both_encodings():
    assert decode_bytes(_utf8_bom_csv("héllo")) == "héllo"
    assert decode_bytes(_utf16_csv("héllo")) == "héllo"


def test_export_date_inferred_from_zip_name(tmp_path):
    exp = load_export(_make_zip(tmp_path))
    assert exp.export_date == "2026-09-07"


def test_posts_parsed_with_unicode_and_provenance(tmp_path):
    exp = load_export(_make_zip(tmp_path))
    assert len(exp.posts) == 1
    p = exp.posts[0]
    assert p["post_type"] == "IG reel"
    assert p["follows"] == "10"
    assert "“Chi Chi” 🎸" in p["caption"]          # unicode survived
    assert p["export_date"] == "2026-09-07"        # provenance stamped
    assert p["source_file"] == "posts.csv"


def test_profile_unpivoted_to_tidy(tmp_path):
    exp = load_export(_make_zip(tmp_path))
    assert exp.profile_daily == [{
        "date": "2025-10-01", "metric": "views", "value": "665",
        "source_file": "Views(1).csv", "export_date": "2026-09-07",
    }]


def test_audience_total_and_sections(tmp_path):
    exp = load_export(_make_zip(tmp_path))
    total = [a for a in exp.audience if a["section"] == "instagram_followers"]
    assert total == [{
        "section": "instagram_followers", "dimension": "total", "value": "4406",
        "value2": "", "source_file": "Audience.csv", "export_date": "2026-09-07",
    }]
    countries = [a for a in exp.audience if a["section"].endswith("countries")]
    assert countries[0]["dimension"] == "India" and countries[0]["value"] == "56.4%"


REAL_EXPORT = Path(
    os.path.expanduser("~/Downloads/Music Data-20260907T100103Z-1-001.zip")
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
