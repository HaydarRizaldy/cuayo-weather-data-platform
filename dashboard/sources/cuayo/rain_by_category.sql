-- Per BMKG weather category: how often it actually rained. Empty -> placeholder row.
select weather_category, lead_bucket, n_pairs, n_known, n_rained, avg_rain_3h_mm,
       max_rain_3h_mm, is_rain_category, false as _placeholder
from marts.mart_rain_by_category
union all
select null::text, null::text, null::bigint, null::bigint, null::bigint, null::numeric,
       null::numeric, null::boolean, true
where not exists (select 1 from marts.mart_rain_by_category)
