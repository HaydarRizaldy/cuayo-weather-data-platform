-- Classic Evidence can't write an empty result (invalid parquet): if the mart is empty,
-- return ONE row marked _placeholder = true. Pages filter `where not _placeholder`.
select *, false as _placeholder from (
select c.adm4, l.city, l.region, l.is_active, c.issued_at, c.forecast_hours, c.matched,
       c.awaiting_actual, c.missing_actual, c.negative_lead
from marts.mart_forecast_match_coverage c
join marts.dim_location l using (adm4)
) s
union all
select null::text, null::text, null::text, null::boolean, null::timestamptz, null::bigint, null::bigint, null::bigint, null::bigint, null::bigint, true
where not exists (select 1 from marts.mart_forecast_match_coverage)
