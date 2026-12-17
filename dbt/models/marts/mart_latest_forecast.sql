-- What BMKG currently says: for each location and upcoming hour, the step from the
-- newest issue time, and within it the slice seen most recently.
{{ config(materialized='view') }}
select distinct on (adm4, valid_at)
    adm4,
    valid_at,
    valid_at_local,
    issued_at,
    lead_hours,
    temperature_c,
    humidity_pct,
    precipitation_mm,
    weather_code,
    wind_speed_kmh
from {{ ref('stg_bmkg__forecast_step') }}
where valid_at >= date_trunc('hour', now())
order by adm4, valid_at, issued_at desc, first_seen_at desc
