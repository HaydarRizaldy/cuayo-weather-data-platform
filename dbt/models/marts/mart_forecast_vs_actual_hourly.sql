-- For the "forecast vs what happened" chart: one row per location x hour over the last
-- 7 days of reanalysis, with the reanalysis temperature and BMKG's forecast for that hour
-- from two lead-time buckets. Within a bucket, the newest issue wins (shortest lead), so
-- each line is "what BMKG said about 0-24 h / 24-48 h before". Null = no forecast from
-- that bucket for the hour (CUAYO only started collecting on 17 Dec 2026).
with pairs as (
    select * from {{ ref('int_forecast_vs_actual') }}
    where valid_at > (select max(valid_at) from {{ ref('stg_openmeteo__hourly') }})
        - interval '7 days'
),
ranked as (
    select
        *,
        row_number() over (
            partition by adm4, valid_at, lead_bucket order by issued_at desc
        ) as rn
    from pairs
    where lead_bucket in ('0-24h', '24-48h')
)
select
    adm4,
    valid_at,
    max(actual_temperature_c)                                                   as actual_temperature_c,
    max(forecast_temperature_c) filter (where lead_bucket = '0-24h')            as forecast_0_24h_temperature_c,
    max(forecast_temperature_c) filter (where lead_bucket = '24-48h')           as forecast_24_48h_temperature_c,
    max(persistence_temperature_c) filter (where lead_bucket = '0-24h')         as persistence_temperature_c
from ranked
where rn = 1
group by adm4, valid_at
