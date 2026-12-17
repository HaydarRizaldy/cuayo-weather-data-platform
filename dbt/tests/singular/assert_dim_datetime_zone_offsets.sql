-- R2: Indonesia has no daylight saving, so WIB/WITA/WIT are fixed UTC+7/+8/+9.
-- Checks dim_datetime's timezone conversions against those fixed offsets.
select *
from {{ ref('dim_datetime') }}
where local_time_wib  <> (hour_utc at time zone 'UTC') + interval '7 hours'
   or local_time_wita <> (hour_utc at time zone 'UTC') + interval '8 hours'
   or local_time_wit  <> (hour_utc at time zone 'UTC') + interval '9 hours'
