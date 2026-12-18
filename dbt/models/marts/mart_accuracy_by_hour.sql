-- Temperature error by local hour of day: does BMKG miss the afternoon peak or the night
-- low? Grain: location x local hour (0-23) x lead bucket. Sums, so any grouping is exact.
with pairs as (
    select
        p.*,
        extract(hour from p.valid_at at time zone l.timezone)::int as local_hour
    from {{ ref('int_forecast_vs_actual') }} p
    join {{ ref('dim_location') }} l using (adm4)
)
select
    adm4,
    local_hour,
    lead_bucket,
    count(*)                     as n_pairs,
    sum(temperature_abs_error_c) as abs_error_sum_c,
    sum(temperature_error_c)     as error_sum_c
from pairs
group by 1, 2, 3
