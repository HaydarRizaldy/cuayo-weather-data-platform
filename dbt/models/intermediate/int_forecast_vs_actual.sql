-- Every BMKG forecast step paired with Open-Meteo reanalysis at the same hour.
-- Inner join: steps whose hour has no reanalysis yet (the future, or yesterday's lag)
-- are left out; mart_pipeline_health counts what's pending.
with forecast as (
    select * from {{ ref('stg_bmkg__forecast_step') }}
),
actual as (
    select
        adm4,
        valid_at,
        temperature_c,
        humidity_pct,
        precipitation_mm,
        -- rain over the 3 hours ending at valid_at (BMKG steps are 3-hourly)
        sum(precipitation_mm) over (
            partition by adm4 order by valid_at
            range between interval '2 hours' preceding and current row
        ) as precipitation_3h_mm
    from {{ ref('stg_openmeteo__hourly') }}
)
select
    f.adm4,
    f.issued_at,
    f.valid_at,
    f.lead_hours,
    case
        when f.lead_hours < 24 then '0-24h'
        when f.lead_hours < 48 then '24-48h'
        else '48-72h'
    end                                             as lead_bucket,
    f.temperature_c                                 as forecast_temperature_c,
    a.temperature_c                                 as actual_temperature_c,
    f.temperature_c - a.temperature_c               as temperature_error_c,
    abs(f.temperature_c - a.temperature_c)          as temperature_abs_error_c,
    f.humidity_pct - a.humidity_pct                 as humidity_error_pct,
    {{ is_rain_desc('f.weather_desc_en') }}         as forecast_rain,
    a.precipitation_3h_mm,
    a.precipitation_3h_mm >= {{ var('rain_threshold_mm') }} as actual_rain
from forecast f
join actual a using (adm4, valid_at)
where f.lead_hours >= 0
