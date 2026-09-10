-- One clean, typed row per post. Metrics are lifetime-cumulative (ADR-0008):
-- a frozen snapshot, not a daily series. If multiple exports are ever loaded,
-- we keep the newest row per post_id.
--
-- The export also contains **collabs** — posts where another account is primary
-- and we are the collaborator. Meta gives the collaborator engagement counts
-- (views, likes, shares, comments, saves) but withholds the audience-side
-- metrics (reach, follows), which belong to the primary account's insights. So
-- `reach is null` is not a data-quality gap on those rows; it is the source's
-- semantics, and `is_collab` is what makes that legible downstream (ADR-0012).
with src as (
    select * from {{ source('raw_instagram', 'posts') }}
),

typed as (
    select
        post_id,
        account_username                                       as primary_account_username,
        account_username != '{{ var("owned_account_username") }}' as is_collab,
        nullif(caption, '')                                    as caption,
        safe_cast(nullif(duration_sec, '') as int64)           as duration_sec,
        safe.parse_timestamp('%m/%d/%Y %H:%M', publish_time)   as published_at,
        permalink,
        post_type,
        post_type = 'IG reel'                                  as is_reel,
        safe_cast(views as int64)                              as views,
        safe_cast(reach as int64)                              as reach,
        safe_cast(likes as int64)                              as likes,
        safe_cast(shares as int64)                             as shares,
        safe_cast(follows as int64)                            as follows,
        safe_cast(comments as int64)                           as comments,
        safe_cast(saves as int64)                              as saves,
        export_date,
        row_number() over (
            partition by post_id order by export_date desc
        ) as _row_num
    from src
)

select * except (_row_num)
from typed
where _row_num = 1
