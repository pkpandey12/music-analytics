-- Grain: one row per post. The engagement/conversion rates are the analytical
-- payoff. follow_rate = follows / reach is the headline metric — which posts
-- turn viewers into followers (ADR-0008).
--
-- Collabs (someone else's post, us as collaborator) arrive with no reach and no
-- follows — Meta gives those to the primary account only (ADR-0012). Every
-- reach-denominated rate is therefore NULL on those rows, which is honest per
-- post but silently misleading in aggregate: averaging over all Reels would mix
-- 27 posts that structurally cannot contribute. `has_audience_metrics` is the
-- filter for that; consumers computing rate averages should apply it.
with posts as (
    select * from {{ ref('stg_instagram__posts') }}
)

select
    post_id,
    primary_account_username,
    is_collab,
    -- Not simply `not is_collab`: it states what the row can actually support,
    -- so a future source of missing reach doesn't quietly break the aggregates.
    reach is not null                                      as has_audience_metrics,
    caption,
    published_at,
    date(published_at)                                     as published_date,
    post_type,
    is_reel,
    duration_sec,
    views,
    reach,
    likes,
    shares,
    follows,
    comments,
    saves,
    likes + comments + shares + saves                      as engagements,
    -- Engagement per *view* works on every row, collab or not — views are the
    -- one audience-side number Meta does share with collaborators.
    round(safe_divide(likes + comments + shares + saves, views) * 100, 3)
                                                           as engagement_per_view_pct,
    round(safe_divide(reach, views) * 100, 3)              as reach_rate_pct,
    round(safe_divide(follows, reach) * 100, 3)            as follow_rate_pct,
    round(safe_divide(saves, reach) * 100, 3)              as save_rate_pct,
    round(safe_divide(likes + comments + shares + saves, reach) * 100, 3)
                                                           as engagement_rate_pct
from posts
