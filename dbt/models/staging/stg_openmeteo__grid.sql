-- Per location: the elevation Open-Meteo corrected ("downscaled") its reanalysis to, and
-- the grid cell it read, from the newest stored response. Open-Meteo takes this elevation
-- from a 90 m terrain model at the requested point, so its temperatures are already
-- adjusted to the village's height, not the ~10 km grid cell's average height.
-- Responses are pruned after 90 days; a location not fetched since then gets nulls.
select distinct on (adm4)
    adm4,
    (payload ->> 'elevation')::numeric as elevation_m,
    (payload ->> 'latitude')::numeric  as grid_lat,
    (payload ->> 'longitude')::numeric as grid_lon,
    fetched_at                         as metadata_fetched_at
from {{ source('raw', 'openmeteo_response') }}
where payload ? 'elevation'
order by adm4, fetched_at desc
