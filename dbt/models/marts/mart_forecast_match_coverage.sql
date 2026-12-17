-- R1: how many forecast hours were paired with reanalysis, and why the rest weren't.
-- Grain: location x issue time.
--   awaiting_actual: forecast hour is later than the newest reanalysis hour for that
--                    location (normal: the future, or Open-Meteo's ~1-day lag)
--   missing_actual:  forecast hour is inside the reanalysis range but has no row (a gap —
--                    should be 0; warned by a test)
--   negative_lead:   forecast hour before its issue time (excluded from accuracy)
{{ config(materialized='view') }}
with latest_actual as (
    select adm4, max(valid_at) as latest_actual_hour
    from {{ ref('stg_openmeteo__hourly') }}
    group by 1
),
f as (
    select
        f.adm4,
        f.issued_at,
        f.valid_at,
        f.lead_hours,
        la.latest_actual_hour,
        exists (
            select 1 from {{ ref('stg_openmeteo__hourly') }} a
            where a.adm4 = f.adm4 and a.valid_at = f.valid_at
        ) as has_actual
    from {{ ref('stg_bmkg__forecast_step') }} f
    left join latest_actual la using (adm4)
)
select
    adm4,
    issued_at,
    count(*)                                                                as forecast_hours,
    count(*) filter (where lead_hours >= 0 and has_actual)                  as matched,
    count(*) filter (where lead_hours < 0)                                  as negative_lead,
    count(*) filter (where lead_hours >= 0 and not has_actual
        and (latest_actual_hour is null or valid_at > latest_actual_hour)) as awaiting_actual,
    count(*) filter (where lead_hours >= 0 and not has_actual
        and valid_at <= latest_actual_hour)                                 as missing_actual
from f
group by 1, 2
