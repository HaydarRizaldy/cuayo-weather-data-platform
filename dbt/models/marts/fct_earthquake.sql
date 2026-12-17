-- One row per earthquake event, with local times and a possible-duplicate flag.
-- BMKG has no event id: the key is origin time + coordinates. If BMKG ever revises an
-- event's location or time, the revision would look like a second event; such near-pairs
-- (within 2 minutes and 100 km) are flagged rather than silently merged or ignored.
with e as (
    select * from {{ ref('stg_bmkg__earthquake') }}
)
select
    e.event_time,
    e.coordinates,
    e.lat,
    e.lon,
    e.magnitude,
    e.depth_km,
    e.region,
    e.tsunami_potential,
    e.felt_report,
    e.is_felt,
    e.feeds,
    (e.event_time at time zone 'Asia/Jakarta')  as event_time_wib,
    (e.event_time at time zone 'Asia/Makassar') as event_time_wita,
    (e.event_time at time zone 'Asia/Jayapura') as event_time_wit,
    exists (
        select 1 from e o
        where (o.event_time, o.coordinates) <> (e.event_time, e.coordinates)
          and abs(extract(epoch from o.event_time - e.event_time)) <= 120
          -- equirectangular distance, km; fine at these scales
          and 111.32 * sqrt(power(o.lat - e.lat, 2)
              + power((o.lon - e.lon) * cos(radians((o.lat + e.lat) / 2)), 2)) <= 100
    ) as possible_duplicate,
    e.first_seen_at
from e
