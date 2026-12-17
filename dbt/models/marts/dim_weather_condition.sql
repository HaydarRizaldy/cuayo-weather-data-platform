-- BMKG weather codes as they appear in the data (no hand-written code list).
-- If one code ever carries several descriptions, the most common one wins.
with counted as (
    select weather_code, weather_desc, weather_desc_en, count(*) as n
    from {{ ref('stg_bmkg__forecast_step') }}
    where weather_code is not null
    group by 1, 2, 3
),
ranked as (
    select *, row_number() over (partition by weather_code order by n desc, weather_desc) as rk
    from counted
)
select
    weather_code,
    weather_desc,
    weather_desc_en,
    {{ is_rain_desc('weather_desc_en') }} as is_rain
from ranked
where rk = 1
