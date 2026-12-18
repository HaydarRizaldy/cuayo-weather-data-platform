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
    -- Skill vs the persistence baseline, kept as SUMS over the same pairs (only pairs with
    -- a baseline value) so any grouping can compute 1 - sum(bmkg) / sum(persistence).
    count(persistence_abs_error_c)                               as skill_n,
    sum(temperature_abs_error_c) filter (where persistence_abs_error_c is not null)
                                                                 as skill_bmkg_abs_error_sum_c,
    sum(persistence_abs_error_c)                                 as skill_persistence_abs_error_sum_c,
    -- Other variables: each has its own count, because either side can be null.
    count(humidity_error_pct)                                    as humidity_n,
    avg(abs(humidity_error_pct))                                 as humidity_mae_pct,
    avg(humidity_error_pct)                                      as humidity_bias_pct,
    count(wind_speed_error_kmh)                                  as wind_n,
    avg(abs(wind_speed_error_kmh))                               as wind_mae_kmh,
    avg(wind_speed_error_kmh)                                    as wind_bias_kmh,
    count(cloud_cover_error_pct)                                 as cloud_n,
    avg(abs(cloud_cover_error_pct))                              as cloud_mae_pct,
    avg(cloud_cover_error_pct)                                   as cloud_bias_pct,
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
