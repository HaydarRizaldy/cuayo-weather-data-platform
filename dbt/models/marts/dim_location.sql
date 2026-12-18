select
    adm4,
    location_name,
    city,
    province,
    region,
    timezone,
    lat,
    lon,
    in_national,
    in_jabodetabek,
    is_active,          -- collected now; inactive rows keep their history
    monitored_from,
    monitored_until,    -- null while active
    g.elevation_m       -- terrain height Open-Meteo downscaled to (90 m DEM); null if unknown
from {{ ref('locations') }}
left join {{ ref('stg_openmeteo__grid') }} g using (adm4)
