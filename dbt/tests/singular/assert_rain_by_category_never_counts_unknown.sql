-- Unknown reanalysis rain must never be counted as rain: rained <= known <= pairs.
select * from {{ ref('mart_rain_by_category') }}
where n_rained > n_known or n_known > n_pairs
