-- Newest BMKG forecast per location and upcoming hour. Local time is formatted here from
-- BMKG's local clock time (verified equal to UTC + zone by dbt), with the zone name.
-- Rainfall keeps NULL ("not reported by BMKG") separate from 0 ("no rain forecast").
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
         else to_char(f.precipitation_mm, 'FM990.0') || ' mm' end as rainfall,
    w.weather_desc_en                                         as weather
from marts.mart_latest_forecast f
join marts.dim_location l using (adm4)
left join marts.dim_weather_condition w using (weather_code)
