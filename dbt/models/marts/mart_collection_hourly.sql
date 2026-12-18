-- Collection timeline: one row per UTC hour from the first to the latest BMKG forecast
-- collection, per hourly source, with how many location runs happened in that hour. Hours
-- with zero runs are KEPT (as 0), so gaps in the schedule are visible instead of silently
-- missing. Ends at the latest run (not now()): the hour in progress isn't a gap, and a
-- collector that stopped altogether is caught by the > 2 h staleness alert (§12e).
{{ config(materialized='view') }}
with bounds as (
    select date_trunc('hour', min(started_at)) as first_hour,
           date_trunc('hour', max(started_at)) as last_hour
    from {{ ref('stg_ops__ingestion_run') }}
    where source = 'bmkg_forecast'
),
hours as (
    select generate_series(first_hour, last_hour, interval '1 hour') as hour_utc from bounds
),
sources as (
    select unnest(array['bmkg_forecast', 'bmkg_earthquake']) as source
),
runs as (
    select
        source,
        date_trunc('hour', started_at)                       as hour_utc,
        count(*)                                             as location_runs,
        count(*) filter (where status in ('success', 'unchanged')) as ok_runs,
        count(*) filter (where status in ('failed', 'quarantined')) as bad_runs
    from {{ ref('stg_ops__ingestion_run') }}
    group by 1, 2
)
select
    s.source,
    h.hour_utc,
    coalesce(r.location_runs, 0) as location_runs,
    coalesce(r.ok_runs, 0)       as ok_runs,
    coalesce(r.bad_runs, 0)      as bad_runs,
    coalesce(r.location_runs, 0) = 0 as is_gap
from hours h
cross join sources s
left join runs r on r.source = s.source and r.hour_utc = h.hour_utc
