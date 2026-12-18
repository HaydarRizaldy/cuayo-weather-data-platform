-- Classic Evidence can't write an empty result (invalid parquet), so an empty mart yields
-- ONE row marked _placeholder = true. Every page query filters `where not _placeholder`.
select
    a.adm4, l.city, l.region, l.in_national, l.in_jabodetabek, l.is_active, l.elevation_m,
    to_char(a.valid_date, 'YYYY-MM-DD') as valid_date, a.lead_bucket, a.n_pairs,
    a.temperature_mae_c, a.temperature_bias_c, a.temperature_rmse_c,
    a.skill_n, a.skill_bmkg_abs_error_sum_c, a.skill_persistence_abs_error_sum_c,
    a.humidity_n, a.humidity_mae_pct, a.humidity_bias_pct,
    a.wind_n, a.wind_mae_kmh, a.wind_bias_kmh,
    a.cloud_n, a.cloud_mae_pct, a.cloud_bias_pct,
    a.rain_scored, a.rain_unknown, a.rain_hits, a.rain_misses,
    a.rain_false_alarms, a.rain_correct_negatives,
    false as _placeholder
from marts.mart_accuracy_daily a
join marts.dim_location l using (adm4)
union all
select
    null::text, null::text, null::text, null::boolean, null::boolean, null::boolean, null::numeric,
    null::text, null::text, null::bigint,
    null::numeric, null::numeric, null::numeric,
    null::bigint, null::numeric, null::numeric,
    null::bigint, null::numeric, null::numeric,
    null::bigint, null::numeric, null::numeric,
    null::bigint, null::numeric, null::numeric,
    null::bigint, null::bigint, null::bigint, null::bigint, null::bigint, null::bigint,
    true
where not exists (select 1 from marts.mart_accuracy_daily)
