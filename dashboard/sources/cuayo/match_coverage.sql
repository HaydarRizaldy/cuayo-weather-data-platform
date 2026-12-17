select c.adm4, l.city, l.region, c.issued_at, c.forecast_hours, c.matched,
       c.awaiting_actual, c.missing_actual, c.negative_lead
from marts.mart_forecast_match_coverage c
join marts.dim_location l using (adm4)
