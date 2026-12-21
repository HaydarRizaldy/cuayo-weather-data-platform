-- Newest BMKG forecast per location and upcoming hour. Local time is formatted here from
-- BMKG's local clock time (verified equal to UTC + zone by dbt), with the zone name.
-- Rainfall keeps NULL ("not reported by BMKG") separate from 0 ("no rain forecast").
-- Classic Evidence can't write an empty result (invalid parquet): if the mart is empty,
-- return ONE row marked _placeholder = true. Pages filter `where not _placeholder`.
select *, false as _placeholder from (
select
    l.city, l.location_name, l.region, l.in_national, l.in_jabodetabek,
    to_char(f.valid_at_local, 'Dy DD Mon HH24:MI') || ' ' ||
        case l.timezone when 'Asia/Makassar' then 'WITA' when 'Asia/Jayapura' then 'WIT'
                        else 'WIB' end                       as local_time,
    f.valid_at                                                as valid_at_utc,
    round(f.lead_hours)::int                                  as lead_h,
    f.temperature_c,
    f.humidity_pct                                            as humidity,   -- 0-100, not a fraction
    f.wind_speed_kmh,
    f.precipitation_mm,
    case when f.precipitation_mm is null then 'not reported'
         -- exact stored value (no rounding): BMKG Terms §9.4 data integrity
         else f.precipitation_mm::numeric::text || ' mm' end as rainfall,
    w.weather_desc_en                                         as weather,
    w.weather_desc                                            as weather_id  -- BMKG's own (Indonesian) wording
from marts.mart_latest_forecast f
join marts.dim_location l using (adm4)
left join marts.dim_weather_condition w using (weather_code)
where l.is_active   -- current monitoring list only
) s
union all
select null::text, null::text, null::text, null::boolean, null::boolean, null::text, null::timestamptz, null::int, null::numeric, null::numeric, null::numeric, null::numeric, null::text, null::text, null::text, true
where not exists (select 1 from marts.mart_latest_forecast)
