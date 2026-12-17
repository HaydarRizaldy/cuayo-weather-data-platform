-- Hourly reanalysis ("actual" weather estimate), one row per location x hour.
select
    adm4,
    valid_at,
    temperature_2m::numeric       as temperature_c,
    relative_humidity_2m::numeric as humidity_pct,
    precipitation::numeric        as precipitation_mm,
    cloud_cover::numeric          as cloud_cover_pct,
    wind_speed_10m::numeric       as wind_speed_kmh,
    wind_direction_10m::numeric   as wind_direction_deg,
    weather_code                           as wmo_weather_code,
    first_loaded_at,
    updated_at
from {{ source('raw', 'openmeteo_hourly') }}
