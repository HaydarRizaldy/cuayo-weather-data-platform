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
    monitored_until     -- null while active
from {{ ref('locations') }}
