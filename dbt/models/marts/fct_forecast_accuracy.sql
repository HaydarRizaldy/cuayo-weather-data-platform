-- Row-level forecast-vs-reanalysis pairs. A view: same size as the forecast table.
{{ config(materialized='view') }}
select * from {{ ref('int_forecast_vs_actual') }}
