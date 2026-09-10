# ADR-0012: Collab posts are modelled explicitly, not treated as missing data

**Status:** accepted (2026-09)

## Context

27 of the 320 posts in the Instagram export (2025-08-30 → 2025-12-31, all Reels)
arrive with **blank `reach` and blank `follows`**. Every other metric on those
rows — views, likes, shares, comments, saves, duration, permalink — is fully
populated, 27/27.

The blanks are not random and not a parsing fault. Every post file is uniformly
18 columns wide and parses cleanly, and the blank set corresponds *exactly* to
the posts whose `account_username` is not ours: 27 out of 27, in both
directions. No post we own is missing reach; no collab has it.

These are **collabs** — posts where another account is primary and we appear as
the collaborator. Meta gives a collaborator the engagement counts but withholds
the audience-side metrics, because reach and follower attribution belong to the
primary account's insights.

This was initially mistaken for a data-quality gap in a date window (the
2025-08-30 → 2025-12-31 clustering is simply when those collabs happened) and,
briefly, for evidence that the wrong account had been exported. Both readings
were wrong, and the cost of leaving them uncorrected in the model would have
been silent: NULL reach flows through `safe_divide` without complaint.

## Decision

Model the distinction explicitly rather than papering over it.

1. `stg_instagram__posts` renames `account_username` → **`primary_account_username`**
   (it identifies whose post it is, not whose export it came from) and derives
   **`is_collab`** from it.
2. The account we own is a project var, `owned_account_username`, not a literal
   buried in a model body.
3. `fct_instagram_post_performance` carries `is_collab` and
   **`has_audience_metrics`** (`reach is not null`). The latter is deliberately
   *not* an alias for `not is_collab`: it states what a row can support, so a
   future cause of missing reach cannot quietly re-enter the aggregates.
4. A singular test, `assert_owned_posts_have_audience_metrics`, asserts that
   missing reach/follows occurs **only** on collabs. If Meta ever drops audience
   metrics on a post we own, that is a real export defect and must not hide
   among the 27 rows already explained away.
5. The mart adds **`engagement_per_view_pct`**, an engagement rate denominated
   on views rather than reach. Views is the one audience-side number Meta does
   share with collaborators, so this is the only engagement rate comparable
   across the whole table.

## Rationale

- Per-post rows were already honest — `safe_divide` yields NULL — but
  *aggregates* were not. A median follow-rate "over 289 Reels" was silently
  computed over 262, and `sum(follows)` spread across a denominator including 27
  posts that structurally cannot contribute.
- Keeping collabs in the table is right: they are real posts with real reach into
  audiences we do not own, and their view and engagement counts are exactly the
  signal a content strategy question wants. Dropping them would discard the
  single best-performing Reel in the dataset (2025-11-13: 3.8M views, 265k
  likes, roughly 100× the next collab).
- A flag beats a filter-by-convention. `has_audience_metrics` makes the
  correct aggregation visible at the point of use, rather than depending on
  every consumer remembering the story.

## Trade-offs accepted

- Consumers must remember to filter. The flag makes it easy, the column
  descriptions state it, but nothing in SQL forces it — a mart-level
  `_reels_rate_summary` model would, and is the obvious follow-up if these
  averages start being quoted regularly.
- `follow_rate_pct`, the headline metric, is undefined for ~9% of Reels and for
  the highest-reach content in the dataset. That is a real limit on what the
  export can answer, not something modelling can recover. The Instagram Graph
  API would not recover it either — the data belongs to the other account.

## Consequences

- Anything referencing `account_username` from the marts must use
  `primary_account_username`.
- The exploration notebook filters rate aggregates on `has_audience_metrics`.
- Row counts are unchanged (320 posts: 293 owned, 27 collab); dbt build 18/18.
