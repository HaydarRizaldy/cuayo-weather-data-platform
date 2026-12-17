-- One row per BMKG earthquake event (deduplicated at ingestion across feeds and runs).
select
    event_time,
    coordinates,
    lat,
    lon,
    magnitude::double precision as magnitude,
    depth_km::double precision  as depth_km,
    region,
    tsunami_potential,
    felt_report,
    shakemap,
    feeds,
    'felt' = any(feeds)          as is_felt,
    first_seen_at,
    last_seen_at
from {{ source('raw', 'bmkg_earthquake') }}
