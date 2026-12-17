-- Every forecast version BMKG published: location x issue time x valid time.
-- A view over staging: raw.bmkg_forecast_step already holds this durably, and a table
-- copy would double the biggest dataset against Neon's free storage (PRD §11).
{{ config(materialized='view') }}
select
    adm4,
    issued_at,
    valid_at,
    valid_at_local,
    lead_hours,
    temperature_c,
    humidity_pct,
    cloud_cover_pct,
    precipitation_mm,
    weather_code,
    wind_speed_kmh,
    wind_direction_deg,
    visibility_km_text,
    first_seen_at
from {{ ref('stg_bmkg__forecast_step') }}
