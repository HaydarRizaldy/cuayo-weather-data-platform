-- BMKG weather categories with BMKG's own Indonesian wording, for the ID/EN switch.
-- Empty dimension -> one placeholder row (classic Evidence can't write an empty result).
select weather_desc_en, weather_desc as weather_desc_id, false as _placeholder
from marts.dim_weather_condition
union all
select null::text, null::text, true
where not exists (select 1 from marts.dim_weather_condition)
