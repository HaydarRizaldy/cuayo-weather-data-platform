-- Hourly reanalysis per location. Incremental: each run picks up rows added or revised
-- since the last run (Open-Meteo revises recent days; ingestion bumps updated_at).
{{ config(
    materialized='incremental',
    unique_key=['adm4', 'valid_at'],
    incremental_strategy='delete+insert',
    on_schema_change='fail',
) }}
select
    adm4,
    valid_at,
    temperature_c,
    humidity_pct,
    precipitation_mm,
    cloud_cover_pct,
    wind_speed_kmh,
    wind_direction_deg,
    wmo_weather_code,
    updated_at
from {{ ref('stg_openmeteo__hourly') }}
{% if is_incremental() %}
where updated_at > (select coalesce(max(updated_at), '-infinity'::timestamptz) from {{ this }})
{% endif %}
