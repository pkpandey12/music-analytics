-- Missing reach/follows is expected on collabs and ONLY on collabs (ADR-0012).
--
-- This is the assertion that keeps the collab explanation honest. If Meta ever
-- withholds audience metrics on a post we own, that is a genuine export defect
-- and it must not hide inside the 27 rows we have already explained away.
--
-- Written as a singular test rather than dbt_utils.expression_is_true so the
-- project keeps its zero-package dependency footprint.
select
    post_id,
    primary_account_username,
    published_at,
    views,
    reach,
    follows
from {{ ref('stg_instagram__posts') }}
where not is_collab
  and (reach is null or follows is null)
