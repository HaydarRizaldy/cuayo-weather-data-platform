-- One row per location x BMKG issue time x forecast valid time, typed and renamed.
select
    adm4,
    analysis_date                                         as issued_at,
    valid_at,
    local_datetime                                        as valid_at_local,
    extract(epoch from (valid_at - analysis_date)) / 3600 as lead_hours,
    t::double precision                                   as temperature_c,
    hu::double precision                                  as humidity_pct,
    tcc::double precision                                 as cloud_cover_pct,
    tp::double precision                                  as precipitation_mm,  -- null = BMKG omitted it
    weather                                               as weather_code,
    weather_desc,
    weather_desc_en,
    ws::double precision                                  as wind_speed_kmh,
    wd_deg::double precision                              as wind_direction_deg,
    vs_text                                               as visibility_km_text,
    first_seen_at
from {{ source('raw', 'bmkg_forecast_step') }}
