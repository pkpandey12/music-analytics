# ADR-0005: Two-tier source model — listening vs monetization

**Status:** accepted (2026-07)

## Context

Empirical reconciliation of overlapping measurements (S4A dashboard streams vs
DistroKid royalty quantities for Spotify, 2024-05 → 2026-04) showed DistroKid
reports only **~48%** of dashboard streams, with monthly ratios ranging
0.05–0.94. Causes: Spotify's ~April 2024 policy paying $0 on tracks under
1,000 trailing-12-month streams; fraud filtering; 2–3 month reporting lag with
restatements (verified: the same sale month appears under multiple reporting
dates). S4A itself is internally consistent (per-song timeline sums match
lifetime snapshots exactly).

## Decision

Model sources in two tiers with distinct semantics, and never blend their
measures:

1. **Authoritative-but-lagged (monetization):** DistroKid. Quantities are
   *royalty-bearing units*, never labelled "streams". Fact table increments by
   **reporting date**; sale-month totals are always recomputed, never cached,
   because history restates.
2. **Fast-but-shallow (listening/engagement):** platform dashboards and APIs.
   Same-day but engagement-only and platform-siloed.

**Monetization rate** (royalty-bearing units ÷ dashboard streams, per month) is
a first-class mart metric — it quantifies what fraction of listening actually
pays.

## Additional semantic rules discovered

- `Quantity` semantics vary by store (Facebook rows are social-media *uses*,
  12k units ≈ $0.36): stores are classified (streaming / social / radio /
  lyrics) in staging and never summed across classes.
- Dashboards may also disagree with each other in definition ("stream" ≠
  "play" ≠ "view"); cross-platform marts present metrics side-by-side, not
  summed.
