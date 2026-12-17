-- The active list must match the agreed allocation (20 = 12 Jabodetabek + 8 other cities,
-- no village in both sets), and retirement dates must agree with is_active.
with active as (
    select
        count(*) as n,
        count(*) filter (where in_jabodetabek) as jabodetabek,
        count(*) filter (where in_national) as national,
        count(*) filter (where in_jabodetabek and in_national) as both_sets
    from {{ ref('dim_location') }}
    where is_active
)
select 'active allocation' as problem, n, jabodetabek, national, both_sets
from active
where n <> 20 or jabodetabek <> 12 or national <> 8 or both_sets <> 0
union all
select 'retirement date mismatch: ' || adm4, null, null, null, null
from {{ ref('dim_location') }}
where (is_active and monitored_until is not null)
   or (not is_active and monitored_until is null)
