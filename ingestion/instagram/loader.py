"""Parse a Meta 'Download Your Information' business export for Instagram.

Design notes (the whole reason this module exists):

* The export mixes encodings *within a single download*: the post-level files
  are UTF-8-with-BOM, while the profile-metric files and Audience.csv are
  UTF-16LE, each prefixed with a spreadsheet ``sep=,`` line. We detect encoding
  per file from the byte-order mark rather than assuming one — a wrong guess
  silently yields either empty output or mojibake, so this is load-bearing.
* Files are classified by *content* (header shape), not filename, because Meta
  suffixes duplicate downloads as ``Views(1).csv`` etc. and the post files are
  named by date-range + asset id.
* Everything is emitted as tidy records carrying provenance (``export_date``,
  ``source_file``) so the raw layer stays append-only and auditable. Type
  casting and business logic belong in dbt, not here (ELT).

Runs with only the standard library: no credentials, no cloud, no pandas.
"""
from __future__ import annotations

import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path


# --- encoding -----------------------------------------------------------------

def decode_bytes(raw: bytes) -> str:
    """Decode a CSV member to text, detecting UTF-8/UTF-16 from the BOM.

    Meta ships both in one export; the BOM is the reliable signal.
    """
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")          # handles LE/BE + strips BOM
    if raw[:3] == b"\xef\xbb\xbf":
        return raw.decode("utf-8-sig")
    # No BOM: prefer UTF-8, fall back to UTF-16 rather than crashing.
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("utf-16")


def _rows(text: str) -> list[list[str]]:
    """CSV rows with the spreadsheet ``sep=,`` preamble stripped."""
    text = text.lstrip("﻿")
    if text.startswith("sep="):
        text = text.split("\n", 1)[1] if "\n" in text else ""
    return [r for r in csv.reader(io.StringIO(text))]


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


# --- result container ---------------------------------------------------------

@dataclass
class InstagramExport:
    export_date: str
    posts: list[dict] = field(default_factory=list)
    profile_daily: list[dict] = field(default_factory=list)   # tidy: date/metric/value
    audience: list[dict] = field(default_factory=list)        # tidy: section/dim/value

    def counts(self) -> dict[str, int]:
        return {
            "posts": len(self.posts),
            "profile_daily": len(self.profile_daily),
            "audience": len(self.audience),
        }


# --- per-file parsers ---------------------------------------------------------

POST_COLUMNS = [
    "post_id", "account_id", "account_username", "account_name", "caption",
    "duration_sec", "publish_time", "permalink", "post_type", "data_comment",
    "date_scope", "views", "reach", "likes", "shares", "follows", "comments",
    "saves",
]


def _parse_posts(rows: list[list[str]], src: str, export_date: str) -> list[dict]:
    if not rows:
        return []
    header = [_slug(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        if not any(cell.strip() for cell in r):
            continue
        rec = dict(zip(header, r))
        # Re-key to our stable names by position when the header matches width,
        # but keep whatever Meta gave us too, for auditability.
        if len(r) == len(POST_COLUMNS):
            rec = dict(zip(POST_COLUMNS, r))
        rec["source_file"] = src
        rec["export_date"] = export_date
        out.append(rec)
    return out


def _parse_profile(rows: list[list[str]], src: str, export_date: str) -> list[dict]:
    """Single-metric daily file -> tidy (date, metric, value) records.

    Layout after ``sep=,`` is stripped:
        ["Views"]                       <- metric title
        ["Date", "Primary"]             <- header
        ["2025-10-01T00:00:00", "665"]  <- data ...
    """
    if len(rows) < 3:
        return []
    metric = _slug(rows[0][0]) if rows[0] else "unknown"
    out = []
    for r in rows[2:]:
        if len(r) < 2 or not r[0].strip():
            continue
        out.append({
            "date": r[0].split("T")[0],
            "metric": metric,
            "value": r[1],
            "source_file": src,
            "export_date": export_date,
        })
    return out


def _parse_audience(rows: list[list[str]], src: str, export_date: str) -> list[dict]:
    """Multi-section snapshot -> tidy (section, dimension, value) records.

    Sections are separated by blank lines; the first line of each is its title.
    """
    out = []
    section = None
    for r in rows:
        cells = [c.strip() for c in r]
        if not any(cells):
            section = None
            continue
        if section is None:
            section = _slug(cells[0])
            continue
        # The followers-total section is a lone scalar preceded by a
        # comma-containing pseudo-header ("IG_ACCOUNT,FOLLOW,UNIQUE_USERS");
        # capture the number, drop the pseudo-header.
        if len(cells) == 1:
            if cells[0].replace(",", "").isdigit():
                out.append({
                    "section": section, "dimension": "total", "value": cells[0],
                    "value2": "", "source_file": src, "export_date": export_date,
                })
            continue
        # Skip a section's own header row (e.g. ["Age","Women","Men"]).
        looks_like_header = cells[0] in ("Age", "Top cities", "Top countries") or (
            len(cells) > 1 and cells[1] in ("Women", "Value")
        )
        if looks_like_header:
            continue
        out.append({
            "section": section,
            "dimension": cells[0],
            "value": cells[1] if len(cells) > 1 else "",
            "value2": cells[2] if len(cells) > 2 else "",
            "source_file": src,
            "export_date": export_date,
        })
    return out


# --- classification + top-level API ------------------------------------------

def _classify(rows: list[list[str]]) -> str:
    flat = " ".join(rows[0]).lower() if rows else ""
    if "post id" in flat:
        return "posts"
    if "instagram followers" in flat or "followers by" in flat:
        return "audience"
    # profile daily: title line then a Date/Primary header
    if len(rows) >= 2 and rows[1] and rows[1][0].strip().lower() == "date":
        return "profile"
    return "unknown"


def _iter_members(source: Path):
    """Yield (name, raw_bytes) for every CSV in a zip or a directory."""
    source = Path(source)
    if source.suffix == ".zip":
        with zipfile.ZipFile(source) as zf:
            for info in zf.infolist():
                if info.filename.lower().endswith(".csv"):
                    yield Path(info.filename).name, zf.read(info)
    else:
        for p in sorted(source.rglob("*.csv")):
            yield p.name, p.read_bytes()


def _infer_export_date(source: Path) -> str:
    m = re.search(r"(20\d{2})(\d{2})(\d{2})T", Path(source).name)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return date.today().isoformat()


def load_export(source: str | Path, export_date: str | None = None) -> InstagramExport:
    """Parse a whole export (zip or unpacked dir) into tidy record sets."""
    source = Path(source)
    export_date = export_date or _infer_export_date(source)
    result = InstagramExport(export_date=export_date)

    parsers = {"posts": _parse_posts, "profile": _parse_profile, "audience": _parse_audience}
    targets = {"posts": result.posts, "profile": result.profile_daily, "audience": result.audience}

    for name, raw in _iter_members(source):
        rows = _rows(decode_bytes(raw))
        kind = _classify(rows)
        if kind == "unknown":
            continue
        targets[kind].extend(parsers[kind](rows, name, export_date))

    return result


if __name__ == "__main__":  # pragma: no cover
    import sys
    exp = load_export(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"export_date={exp.export_date}  counts={exp.counts()}")
