-- Grain: one row per post. The engagement/conversion rates are the analytical
-- payoff. follow_rate = follows / reach is the headline metric — which posts
-- turn viewers into followers (ADR-0008).
with posts as (
    select * from {{ ref('stg_instagram__posts') }}
)

select
    post_id,
    account_username,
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
    round(safe_divide(reach, views) * 100, 3)              as reach_rate_pct,
    round(safe_divide(follows, reach) * 100, 3)            as follow_rate_pct,
    round(safe_divide(saves, reach) * 100, 3)              as save_rate_pct,
    round(safe_divide(likes + comments + shares + saves, reach) * 100, 3)
                                                           as engagement_rate_pct
from posts
