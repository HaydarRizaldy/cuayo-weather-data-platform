-- Hourly collection timeline (UTC hours, zero-filled). The label is formatted HERE in WIB
-- so the browser can't shift it. Empty -> placeholder row.
select source,
       hour_utc,
       to_char(hour_utc at time zone 'Asia/Jakarta', 'FMDD Mon HH24') || 'h' as hour_wib,
       location_runs, ok_runs, bad_runs, is_gap, false as _placeholder
from marts.mart_collection_hourly
union all
select null::text, null::timestamptz, null::text, null::bigint, null::bigint, null::bigint,
       null::boolean, true
where not exists (select 1 from marts.mart_collection_hourly)
