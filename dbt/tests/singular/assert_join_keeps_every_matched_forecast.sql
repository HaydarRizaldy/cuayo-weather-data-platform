-- R1: the forecast/actual join returns exactly one row per forecast hour that has
-- reanalysis, with no duplicates (fan-out) and no losses. Returns a row on mismatch.
with expected as (
    select count(*) as n
    from {{ ref('stg_bmkg__forecast_step') }} f
    where f.lead_hours >= 0
      and exists (
          select 1 from {{ ref('stg_openmeteo__hourly') }} a
          where a.adm4 = f.adm4 and a.valid_at = f.valid_at
      )
),
actual as (
    select count(*) as n from {{ ref('int_forecast_vs_actual') }}
)
select expected.n as expected_rows, actual.n as joined_rows
from expected, actual
where expected.n <> actual.n
