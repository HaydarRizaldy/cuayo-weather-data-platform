-- Daily accuracy per location and lead-time bucket (local date of the forecast time).
-- Incremental: re-computes the last N days on every run, because reanalysis for those
-- days can still be revised and new forecast/actual pairs keep arriving.
{{ config(
    materialized='incremental',
    unique_key=['adm4', 'valid_date', 'lead_bucket'],
    incremental_strategy='delete+insert',
    on_schema_change='fail',
) }}
with pairs as (
    select p.*, (p.valid_at at time zone l.timezone)::date as valid_date
    from {{ ref('int_forecast_vs_actual') }} p
    join {{ ref('dim_location') }} l using (adm4)
)
select
    adm4,
    valid_date,
    lead_bucket,
    count(*)                                                     as n_pairs,
    avg(temperature_abs_error_c)                                 as temperature_mae_c,
    avg(temperature_error_c)                                     as temperature_bias_c,
    sqrt(avg(temperature_error_c ^ 2))                           as temperature_rmse_c,
    -- Rain is scored only where both sides are known; the rest is counted, not dropped.
    count(*) filter (where forecast_rain is not null and actual_rain is not null) as rain_scored,
    count(*) filter (where forecast_rain is null or actual_rain is null)          as rain_unknown,
    count(*) filter (where forecast_rain and actual_rain)        as rain_hits,
    count(*) filter (where not forecast_rain and actual_rain)    as rain_misses,
    count(*) filter (where forecast_rain and not actual_rain)    as rain_false_alarms,
    count(*) filter (where not forecast_rain and not actual_rain) as rain_correct_negatives
from pairs
{% if is_incremental() %}
-- coalesce: an empty table must load everything, not compare against null (= nothing)
where valid_date >= (select coalesce(max(valid_date), '1900-01-01'::date) from {{ this }})
    - {{ var('incremental_lookback_days') }}
{% endif %}
group by 1, 2, 3
