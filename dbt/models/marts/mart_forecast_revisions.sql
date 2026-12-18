-- How BMKG's forecast for one hour changes across successive issues, and whether the
-- newest issue is closer to what happened. Grain: location x valid hour, only hours that
-- have reanalysis and at least two BMKG issues.
with p as (
    select
        adm4, valid_at, issued_at, lead_hours, forecast_temperature_c, actual_temperature_c,
        row_number() over w_old as rn_old,
        row_number() over w_new as rn_new,
        count(*) over (partition by adm4, valid_at) as n_issues
    from {{ ref('int_forecast_vs_actual') }}
    window
        w_old as (partition by adm4, valid_at order by issued_at),
        w_new as (partition by adm4, valid_at order by issued_at desc)
)
select
    adm4,
    valid_at,
    max(n_issues)                                                   as n_issues,
    max(actual_temperature_c)                                       as actual_temperature_c,
    max(forecast_temperature_c) filter (where rn_old = 1)           as oldest_forecast_c,
    max(lead_hours) filter (where rn_old = 1)                       as oldest_lead_hours,
    max(forecast_temperature_c) filter (where rn_new = 1)           as newest_forecast_c,
    max(lead_hours) filter (where rn_new = 1)                       as newest_lead_hours,
    max(forecast_temperature_c) - min(forecast_temperature_c)       as forecast_range_c,
    abs(max(forecast_temperature_c) filter (where rn_old = 1) - max(actual_temperature_c))
                                                                    as oldest_abs_error_c,
    abs(max(forecast_temperature_c) filter (where rn_new = 1) - max(actual_temperature_c))
                                                                    as newest_abs_error_c
from p
group by 1, 2
having max(n_issues) >= 2
