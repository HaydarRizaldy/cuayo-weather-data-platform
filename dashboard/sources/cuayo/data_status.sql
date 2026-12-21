-- One row: how much data the dashboard stands on. All dates/times are formatted HERE,
-- with an explicit timezone, and passed as text: the browser must not re-interpret them.
select
    to_char((select min(issued_at) from marts.fct_forecast_snapshot) at time zone 'Asia/Jakarta',
            'FMDD FMMonth YYYY')                                       as since_label,
    to_char((select max(first_seen_at) from marts.fct_forecast_snapshot) at time zone 'Asia/Jakarta',
            'FMDD FMMonth YYYY')                                       as access_label,
    to_char((select max(valid_at) from marts.fct_weather_actual) at time zone 'UTC',
            'FMDD FMMonth YYYY HH24:00') || ' UTC'                     as reanalysis_label,
    -- newest BMKG fetch with its time (UTC), and the collection period in WIB days
    to_char((select max(first_seen_at) from marts.fct_forecast_snapshot) at time zone 'UTC',
            'FMDD Mon YYYY, HH24:MI') || ' UTC'                       as updated_label,
    (select case
        when to_char(a, 'YYYY-MM') = to_char(b, 'YYYY-MM') then to_char(a, 'FMDD') || ' – ' || to_char(b, 'FMDD Mon YYYY')
        when to_char(a, 'YYYY') = to_char(b, 'YYYY') then to_char(a, 'FMDD Mon') || ' – ' || to_char(b, 'FMDD Mon YYYY')
        else to_char(a, 'FMDD Mon YYYY') || ' – ' || to_char(b, 'FMDD Mon YYYY') end
     from (select min(issued_at) at time zone 'Asia/Jakarta' as a,
                  max(first_seen_at) at time zone 'Asia/Jakarta' as b
           from marts.fct_forecast_snapshot) p)                       as period_label,
    (select count(*) from marts.fct_forecast_snapshot)                 as forecast_hours,
    (select count(distinct issued_at) from marts.fct_forecast_snapshot) as forecast_issues,
    (select coalesce(sum(matched), 0) from marts.mart_forecast_match_coverage)        as matched_pairs,
    (select coalesce(sum(awaiting_actual), 0) from marts.mart_forecast_match_coverage) as awaiting_actual,
    (select coalesce(sum(missing_actual), 0) from marts.mart_forecast_match_coverage)  as missing_actual,
    (select count(distinct valid_date) from marts.mart_accuracy_daily) as days_with_accuracy
