-- BMKG earthquakes, one row per event. Times formatted HERE with explicit zones (WIB, and
-- UTC) so the browser can't shift them. Empty mart -> one marked placeholder row.
select *, false as _placeholder from (
select
    to_char(event_time at time zone 'Asia/Jakarta', 'YYYY-MM-DD HH24:MI') || ' WIB' as time_wib,
    to_char(event_time at time zone 'UTC', 'YYYY-MM-DD HH24:MI') || ' UTC'          as time_utc,
    event_time,
    lat, lon, magnitude, depth_km, region,
    -- BMKG sometimes sends blank text: same dash as missing (Evidence's table search errors on '')
    coalesce(nullif(trim(tsunami_potential), ''), '–') as tsunami_potential,
    coalesce(nullif(trim(felt_report), ''), '–')       as felt_report,
    is_felt,
    array_to_string(feeds, ', ')     as feeds,
    possible_duplicate,
    round(seen_after_minutes::numeric) as seen_after_minutes, -- null = happened before collection began
    -- access date = latest day the earthquake feeds were fetched (WIB)
    (select to_char(max(run_date_wib), 'FMDD FMMonth YYYY') from marts.mart_pipeline_health
      where source = 'bmkg_earthquake')                       as access_label
from marts.fct_earthquake
) s
union all
select null::text, null::text, null::timestamptz, null::double precision, null::double precision,
       null::numeric, null::numeric, null::text, null::text, null::text,
       null::boolean, null::text, null::boolean, null::numeric, null::text, true
where not exists (select 1 from marts.fct_earthquake)
