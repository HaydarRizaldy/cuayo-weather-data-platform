-- Every BMKG forecast step paired with Open-Meteo reanalysis at the same hour.
-- Grain: location x issue time x valid time (same as the forecast; the actual side is
-- unique on location x hour, so the join cannot fan out — tested).
-- Inner join: forecast hours without reanalysis are excluded here and counted, by
-- reason, in mart_forecast_match_coverage.
with forecast as (
    select * from {{ ref('stg_bmkg__forecast_step') }}
),
actual as (
    select
        adm4,
        valid_at,
        temperature_c,
        humidity_pct,
        cloud_cover_pct,
        wind_speed_kmh,
        precipitation_mm,
        count(*) over w3h                as hours_in_window,
        count(precipitation_mm) over w3h as precipitation_hours_known,
        sum(precipitation_mm) over w3h   as precipitation_sum
    from {{ ref('stg_openmeteo__hourly') }}
    window w3h as (
        partition by adm4 order by valid_at
        range between interval '2 hours' preceding and current row
    )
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
    f.cloud_cover_pct - a.cloud_cover_pct           as cloud_cover_error_pct,
    f.wind_speed_kmh - a.wind_speed_kmh             as wind_speed_error_kmh,
    -- Naive baseline ("persistence"): the reanalysis temperature at the same clock hour on
    -- the last day that had fully happened when BMKG issued the forecast, i.e.
    -- valid_at - 24 h x ceil(lead / 24) (at least 24 h). It only uses information that
    -- existed at issue time. Skill = 1 - MAE(BMKG) / MAE(persistence). Null when that
    -- hour has no reanalysis row (left join: never drops a pair).
    p.temperature_c                                 as persistence_temperature_c,
    abs(p.temperature_c - a.temperature_c)          as persistence_abs_error_c,
    f.precipitation_mm                              as forecast_precipitation_mm, -- null = BMKG omitted it
    f.weather_desc_en                               as forecast_weather_desc_en,  -- BMKG category, as published
    {{ is_rain_desc('f.weather_desc_en') }}         as forecast_rain,             -- null = no category
    -- Rain over the 3 hours ending at valid_at (BMKG steps are 3-hourly). Known only when
    -- all 3 hourly rows exist AND all 3 have a value: a missing hour makes the total
    -- unknown (null), never a smaller number.
    case
        when a.hours_in_window = 3 and a.precipitation_hours_known = 3
            -- exact decimal sum (numeric inputs since migration 005): no rounding needed
            then a.precipitation_sum
    end                                             as precipitation_3h_mm,
    case
        when a.hours_in_window = 3 and a.precipitation_hours_known = 3
            then a.precipitation_sum >= {{ var('rain_threshold_mm') }}
    end                                             as actual_rain                -- null = unknown
from forecast f
join actual a using (adm4, valid_at)
left join {{ ref('stg_openmeteo__hourly') }} p
    on  p.adm4 = f.adm4
    and p.valid_at = f.valid_at
        - interval '24 hours' * greatest(1, ceil(f.lead_hours / 24.0))
where f.lead_hours >= 0
