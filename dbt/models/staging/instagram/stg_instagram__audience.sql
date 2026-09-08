-- Follower snapshot sections. Values are strings like "56.4%" or "4406";
-- expose a numeric form for the percentages/counts alongside the raw label.
with src as (
    select * from {{ source('raw_instagram', 'audience') }}
)

select
    section,
    dimension,
    value,
    safe_cast(replace(value, '%', '') as float64) as value_numeric,
    nullif(value2, '')                            as value2,
    export_date
from src
