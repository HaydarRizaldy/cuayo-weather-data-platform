-- Classic Evidence can't write an empty result (invalid parquet): if the mart is empty,
-- return ONE row marked _placeholder = true. Pages filter `where not _placeholder`.
select *, false as _placeholder from (
select source, to_char(run_date_wib, 'YYYY-MM-DD') as run_date_wib, runs, location_runs,
       success, unchanged, skipped, quarantined, failed, precipitation_null_rate
from marts.mart_pipeline_health
) s
union all
select null::text, null::text, null::bigint, null::bigint, null::bigint, null::bigint, null::bigint, null::bigint, null::bigint, null::numeric, true
where not exists (select 1 from marts.mart_pipeline_health)
