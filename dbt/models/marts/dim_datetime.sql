-- One row per UTC hour, from the start of the reanalysis backfill to 4 days ahead,
-- with local clock time in Indonesia's three zones.
with bounds as (
    select
        date_trunc('hour', least(
            (select min(valid_at) from {{ ref('stg_openmeteo__hourly') }}),
            (select min(valid_at) from {{ ref('stg_bmkg__forecast_step') }})
        )) as first_hour,
        date_trunc('hour', now()) + interval '4 days' as last_hour
)
select
    h                                          as hour_utc,
    h::date                                    as date_utc,
    extract(hour from h)::int                  as hour_of_day_utc,
    extract(isodow from h)::int                as iso_day_of_week,
    (h at time zone 'Asia/Jakarta')            as local_time_wib,
    (h at time zone 'Asia/Makassar')           as local_time_wita,
    (h at time zone 'Asia/Jayapura')           as local_time_wit
from bounds, generate_series(bounds.first_hour, bounds.last_hour, interval '1 hour') as h
