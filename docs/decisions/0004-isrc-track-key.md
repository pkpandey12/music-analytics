# ADR-0004: ISRC as the conformed track key

**Status:** accepted (2026-07)

## Context

The same recording has different display titles across sources: DistroKid says
`Meghnad` by "Sage Vapid, Alf4zi"; Spotify says `Meghnad`; Apple says
`Meghnad (feat. Alf4zi)`. String joins on title are not viable. Cross-platform
analysis needs one canonical track identity.

## Decision

`dim_track` is keyed on **ISRC** (International Standard Recording Code), the
industry-standard per-recording identifier.

## Rationale

- The DistroKid royalty export carries ISRC on 100% of rows (verified: 31
  ISRCs mapping 1:1 to 31 titles) — the authoritative source already speaks it.
- The **public** Spotify Web API exposes each track's ISRC
  (`external_ids.isrc`), so the Spotify↔ISRC mapping is automatable via an API
  that is legitimate to use.
- Apple display titles are mapped via a small dbt seed file (manual, ~31 rows,
  changes only on release).

## Trade-offs accepted

- ISRC identifies a *recording*: remixes/re-recordings get new ISRCs and are
  therefore distinct tracks in the model (correct for royalty analysis; a
  "song family" grouping can be layered on later if needed).
- YouTube videos map many-to-one to recordings (and some content is not a
  recording at all); the video→ISRC mapping lives in the same seed, nullable.
