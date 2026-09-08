-- Daily profile metrics, typed. These are true per-day values (unlike the
-- cumulative post metrics), so they can be summed and trended directly.
with src as (
    select * from {{ source('raw_instagram', 'profile_daily') }}
)

select
    safe_cast(`date` as date) as activity_date,
    metric,
    safe_cast(value as int64) as value,
    export_date
from src
where `date` is not null
