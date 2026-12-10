#!/usr/bin/env bash
# Upload a new export to the Cloud Storage bucket (and keep a local copy).
#
#   ./upload.sh instagram ~/Downloads/'Music Data-2026-12-10.zip'
#   ./upload.sh distrokid ~/Downloads/DistroKid_1765000000000.tsv
#   ./upload.sh instagram ~/Downloads/meta_folder/ --date 2026-12-01
#
# Inputs can be a .zip (unpacked here, so the bucket only ever holds the loose
# CSVs the source produced), .csv/.tsv files, or a folder of them. Files land at
#   $MUSIC_BUCKET/raw/<source>/_exports/export_date=YYYY-MM-DD/
#   $MUSIC_DATA_DIR/<source>/export_date=YYYY-MM-DD/
# Re-running for the same date overwrites same-named files, so it is safe to repeat.
set -euo pipefail

BUCKET="${MUSIC_BUCKET:-gs://sage-vapid-analytics-landing}"
BUCKET="${BUCKET%/}"
DATA_DIR="${MUSIC_DATA_DIR:-$HOME/music-analytics-exports}"

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

[[ $# -ge 2 ]] || usage
source_name="$1"; shift
case "$source_name" in
  instagram|distrokid) ;;
  *) echo "error: source must be 'instagram' or 'distrokid', got '$source_name'" >&2; exit 1 ;;
esac

export_date="$(date +%F)"
inputs=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --date) export_date="${2:?--date needs YYYY-MM-DD}"; shift 2 ;;
    -h|--help) usage ;;
    *) inputs+=("$1"); shift ;;
  esac
done
[[ "$export_date" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "error: --date must be YYYY-MM-DD" >&2; exit 1; }
[[ ${#inputs[@]} -gt 0 ]] || usage

dest="$DATA_DIR/$source_name/export_date=$export_date"
remote="$BUCKET/raw/$source_name/_exports/export_date=$export_date/"
mkdir -p "$dest"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Copy every .csv/.tsv found under $1 into $dest, flattening folders.
collect() {
  find "$1" -type f \( -iname '*.csv' -o -iname '*.tsv' \) -not -path '*/__MACOSX/*' -print0 |
    while IFS= read -r -d '' f; do cp "$f" "$dest/"; done
}

for input in "${inputs[@]}"; do
  if [[ ! -e "$input" ]]; then
    echo "error: $input does not exist" >&2; exit 1
  elif [[ -d "$input" ]]; then
    collect "$input"
  elif [[ "${input,,}" == *.zip ]]; then
    unpack="$tmp/$(basename "$input")"
    mkdir -p "$unpack" && unzip -q -o "$input" -d "$unpack"
    collect "$unpack"
  elif [[ "${input,,}" == *.csv || "${input,,}" == *.tsv ]]; then
    cp "$input" "$dest/"
  else
    echo "error: $input is not a .zip, .csv, .tsv or folder" >&2; exit 1
  fi
done

count="$(find "$dest" -maxdepth 1 -type f \( -iname '*.csv' -o -iname '*.tsv' \) | wc -l | tr -d ' ')"
[[ "$count" -gt 0 ]] || { echo "error: no .csv/.tsv files found in the inputs" >&2; exit 1; }

echo "local copy: $dest ($count files)"
gcloud storage cp "$dest"/* "$remote"
echo "uploaded:   $remote"
echo "next:       re-run music_analytics.ipynb to refresh dashboard.html"
