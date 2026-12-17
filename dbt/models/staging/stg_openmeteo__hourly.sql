-- Hourly reanalysis ("actual" weather estimate), one row per location x hour.
select
    adm4,
    valid_at,
    temperature_2m::double precision       as temperature_c,
    relative_humidity_2m::double precision as humidity_pct,
    precipitation::double precision        as precipitation_mm,
    cloud_cover::double precision          as cloud_cover_pct,
    wind_speed_10m::double precision       as wind_speed_kmh,
    wind_direction_10m::double precision   as wind_direction_deg,
    weather_code                           as wmo_weather_code,
    first_loaded_at,
    updated_at
from {{ source('raw', 'openmeteo_hourly') }}
