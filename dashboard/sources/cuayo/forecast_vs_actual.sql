-- Last 7 days of reanalysis per place and hour, with BMKG's forecasts for that hour.
-- Times are formatted HERE in each place's own timezone (text), so the browser can't shift
-- them. One placeholder row when the mart is empty (see accuracy_daily.sql).
select
    l.city, l.location_name,
    to_char(m.valid_at at time zone l.timezone, 'FMDD Mon HH24') || 'h' as local_time,
    m.valid_at                                                        as valid_at_utc,
    m.actual_temperature_c, m.forecast_0_24h_temperature_c,
    m.forecast_24_48h_temperature_c, m.persistence_temperature_c,
    false as _placeholder
from marts.mart_forecast_vs_actual_hourly m
join marts.dim_location l using (adm4)
where l.is_active
union all
select null::text, null::text, null::text, null::timestamptz,
       null::numeric, null::numeric, null::numeric, null::numeric, true
where not exists (select 1 from marts.mart_forecast_vs_actual_hourly)
