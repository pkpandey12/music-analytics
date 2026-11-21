# ADR-0013: Decommission the YouTube ingestion phase

**Status:** accepted (2026-11)

## Context

YouTube was the *original* Phase 1: the richest API of any source here, the only
one offering true retention curves, and the reason the roadmap was shaped around
it. [ADR-0008](0008-instagram-first-and-export-only.md) demoted it to a later
phase when the Instagram export turned out to be already in hand.

Deferring it surfaced the thing that actually settles the question: the channel's
view counts are low enough that nothing a retention curve could reveal would
change a decision. A pipeline whose output cannot change behaviour is cost
without return, and the cost here is not small — OAuth credential handling,
quota management, incremental extraction, and a video-to-recording mapping that
[ADR-0004](0004-isrc-track-key.md) already flags as many-to-one and partly
unmappable.

## Decision

Drop the YouTube phase. No API client, no ingestion, no models. YouTube is out of
scope for this pipeline, not merely postponed.

Phase numbers are **not** renumbered — existing ADRs reference "Phase 3" and
"Phase 4" by number, and silently shifting them underneath would make those
references wrong. Phase 2 simply stands vacated, with this ADR as the marker.

## Rationale

- Data volume does not justify the build. The questions the pipeline exists to
  answer are about which songs and which content earn attention; on this channel
  YouTube contributes too little of either to move an answer.
- It was the single largest remaining source of accidental complexity: the only
  planned source needing OAuth, token refresh, quota budgeting and incremental
  state, none of which any current source requires.
- The retention argument was the whole case for YouTube, and retention only pays
  off at a volume this channel does not have. Keeping a phase on the roadmap for
  a capability we would not act on is roadmap debt.

## Trade-offs accepted

- **No retention data anywhere in the pipeline.** Instagram post metrics are
  lifetime-cumulative ([ADR-0008](0008-instagram-first-and-export-only.md)) and
  the collaborator daily series only gives account-level shape, so nothing here
  shows how a single piece of content performed *over time*. This is accepted
  deliberately rather than overlooked.
- **No OAuth anywhere.** Every source is now either a manual export or an
  unauthenticated API. That is simpler, but it means the pipeline no longer
  demonstrates credential handling — a real gap if this is ever read as a
  portfolio piece. Worth a deliberate choice later, not an accident of this one.
- Reversible at any time: this ADR removes a plan, not working code.

## Consequences

- The YouTube node is removed from the README architecture diagram and from the
  two-tier source table.
- Phase 2 is marked vacated in the status list; Phases 3–5 keep their numbers.
- [ADR-0008](0008-instagram-first-and-export-only.md)'s "YouTube moves to a later
  phase" is superseded by this.
