-- Hours BMKG forecast more than once: oldest vs newest issue. Empty -> placeholder row.
select l.city, r.n_issues, r.oldest_lead_hours, r.newest_lead_hours, r.forecast_range_c,
       r.oldest_abs_error_c, r.newest_abs_error_c, false as _placeholder
from marts.mart_forecast_revisions r
join marts.dim_location l using (adm4)
where l.is_active
union all
select null::text, null::bigint, null::numeric, null::numeric, null::numeric,
       null::numeric, null::numeric, true
where not exists (select 1 from marts.mart_forecast_revisions)
