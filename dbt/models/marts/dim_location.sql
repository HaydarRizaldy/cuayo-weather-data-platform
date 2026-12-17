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
    in_jabodetabek
from {{ ref('locations') }}
