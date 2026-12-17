-- R2: BMKG gives each step's local wall-clock time. Converting our stored UTC time with
-- the location's timezone (WIB / WITA / WIT) must give the same clock time. Catches a
-- wrong timezone in the seed, a wrong UTC reading of BMKG times, or a BMKG change.
select f.adm4, l.timezone, f.valid_at, f.valid_at_local,
       (f.valid_at at time zone l.timezone) as converted
from {{ ref('stg_bmkg__forecast_step') }} f
join {{ ref('dim_location') }} l using (adm4)
where (f.valid_at at time zone l.timezone) <> f.valid_at_local
