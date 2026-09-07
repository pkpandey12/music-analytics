# ADR-0009: Manual capture is quarterly-and-whenever, not a monthly ritual

**Status:** accepted (2026-09) — supersedes the monthly-ritual assumption in ADR-0003

## Context

The original design assumed a disciplined monthly manual export (S4A, AM4A,
DistroKid). In practice the first scheduled capture (2026-08-01) was missed, and
the maintainer confirmed a strict monthly ritual is not sustainable. A pipeline
whose correctness depends on remembering a monthly chore is mis-designed.

## Decision

Classify manual sources by whether they restate history, and set cadence
accordingly:

- **Self-healing (restate full history): capture whenever convenient
  (~quarterly).** DistroKid royalty TSV, S4A audience/per-song *timelines*,
  Apple *since-inception* exports, Instagram re-exports. Missing a month loses
  nothing — the next export back-fills it.
- **Decaying (trailing-window snapshots): accept coarse resolution.** S4A
  songs/playlists snapshots are the only truly perishable data. Rather than
  depend on discipline, we accept that save-rate trend resolution will be
  coarse/gappy, and treat any snapshot we do catch as a bonus.

## Rationale

- Matches effort to actual data value: the perishable data is also the least
  important slice, so the design stops optimising for it.
- Removes the single largest operational fragility (human memory) from the
  correctness path.

## Consequences

- The August 2026 miss cost approximately nothing (one snapshot data point in a
  trend that had not started).
- If S4A snapshot history later proves valuable enough, revisit an automated
  (unofficial-API) capture — eyes open on the ToS/fragility trade-off from
  ADR-0003 — rather than reinstating a manual ritual.
