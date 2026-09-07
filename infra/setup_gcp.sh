#!/usr/bin/env bash
# GCP foundation for the music analytics pipeline.
# Prereqs: `gcloud auth login` completed, billing account created in the console.
# Safe to re-run: every command either succeeds or fails loudly on "already exists".
set -euo pipefail

# ---- Configuration -----------------------------------------------------------
# Project IDs are global across all of GCP — append digits if this is taken.
PROJECT_ID="sage-vapid-analytics"

# London region: UK data residency (a real consideration for UK employers),
# and the landing bucket MUST be co-located with BigQuery — load jobs cannot
# cross regions.
REGION="europe-west2"

# Bucket names are also global; deriving from the project id keeps it unique.
LANDING_BUCKET="gs://${PROJECT_ID}-landing"

# ---- Project -----------------------------------------------------------------
gcloud projects create "${PROJECT_ID}" --name="Music Analytics"
gcloud config set project "${PROJECT_ID}"

# Link billing (needed even at $0 usage: unlocks full BigQuery, removes the
# sandbox's 60-day table expiry). Find the account id with:
#   gcloud billing accounts list
# then run:
#   gcloud billing projects link "${PROJECT_ID}" --billing-account=XXXXXX-XXXXXX-XXXXXX

# ---- APIs --------------------------------------------------------------------
# Services are opt-in per project; enable only what the pipeline uses.
gcloud services enable bigquery.googleapis.com storage.googleapis.com

# ---- Landing zone bucket -----------------------------------------------------
# --uniform-bucket-level-access: one IAM policy for the whole bucket, no
#   per-object ACLs to reason about (current best practice).
# --public-access-prevention: this data is personal; belt and braces.
gcloud storage buckets create "${LANDING_BUCKET}" \
  --location="${REGION}" \
  --uniform-bucket-level-access \
  --public-access-prevention

# ---- Smoke tests -------------------------------------------------------------
echo "smoke test $(date -u +%FT%TZ)" | gcloud storage cp - "${LANDING_BUCKET}/_smoke_test.txt"
bq query --use_legacy_sql=false --location="${REGION}" 'SELECT "bigquery reachable" AS status'

echo "GCP foundation ready: project=${PROJECT_ID}, bucket=${LANDING_BUCKET}, region=${REGION}"

# Note: no BigQuery datasets yet — raw_* datasets are created by the phase-1
# loaders and staging/marts by dbt, each where it's first needed.
# Note: no service-account key files. Local development uses your own identity
# via Application Default Credentials (`gcloud auth application-default login`);
# CI gets short-lived credentials later (phase 3) — long-lived keys on disk are
# a liability we simply never create.
