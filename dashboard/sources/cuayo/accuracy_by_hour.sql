-- Temperature error by local hour of day, per place and lead bucket (sums).
-- Empty mart -> one placeholder row (see accuracy_daily.sql).
select l.city, l.region, l.is_active, m.local_hour, m.lead_bucket, m.n_pairs,
       m.abs_error_sum_c, m.error_sum_c, false as _placeholder
from marts.mart_accuracy_by_hour m
join marts.dim_location l using (adm4)
union all
select null::text, null::text, null::boolean, null::int, null::text, null::bigint,
       null::numeric, null::numeric, true
where not exists (select 1 from marts.mart_accuracy_by_hour)
