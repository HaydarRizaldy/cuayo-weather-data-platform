-- Does "heavy rain" mean heavy rain? Per BMKG weather category and lead bucket: how often
-- it actually rained (>= rain_threshold_mm over the 3 hours ending at the forecast time),
-- and how much. Hours where the reanalysis total is unknown are counted, not scored.
select
    coalesce(forecast_weather_desc_en, '(no category)')            as weather_category,
    lead_bucket,
    count(*)                                                      as n_pairs,
    count(actual_rain)                                            as n_known,
    count(*) filter (where actual_rain)                           as n_rained,
    avg(precipitation_3h_mm)                                      as avg_rain_3h_mm,
    max(precipitation_3h_mm)                                      as max_rain_3h_mm,
    bool_or(forecast_rain)                                        as is_rain_category
from {{ ref('int_forecast_vs_actual') }}
group by 1, 2
