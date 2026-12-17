-- Daily operations view: run outcomes per source, and BMKG rainfall completeness.
{{ config(materialized='view') }}
with runs as (
    select
        source,
        (started_at at time zone 'Asia/Jakarta')::date as run_date_wib,
        count(*)                                       as location_runs,
        count(*) filter (where status = 'success')     as success,
        count(*) filter (where status = 'unchanged')   as unchanged,
        count(*) filter (where status = 'skipped')     as skipped,
        count(*) filter (where status = 'quarantined') as quarantined,
        count(*) filter (where status = 'failed')      as failed,
        count(distinct run_id)                         as runs
    from {{ ref('stg_ops__ingestion_run') }}
    group by 1, 2
),
rain_completeness as (
    select
        'bmkg_forecast'                                 as source,
        (first_seen_at at time zone 'Asia/Jakarta')::date as run_date_wib,
        avg(case when precipitation_mm is null then 1.0 else 0.0 end) as precipitation_null_rate
    from {{ ref('stg_bmkg__forecast_step') }}
    group by 1, 2
)
select r.*, c.precipitation_null_rate
from runs r
left join rain_completeness c using (source, run_date_wib)
