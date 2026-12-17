-- R1: matched + awaiting + missing + negative_lead = all forecast hours, per issue time.
select *
from {{ ref('mart_forecast_match_coverage') }}
where matched + awaiting_actual + missing_actual + negative_lead <> forecast_hours
