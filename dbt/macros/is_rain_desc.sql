{# "Forecast rain" for accuracy scoring: BMKG's own rain/thunder/drizzle categories.
   One definition, used by dim_weather_condition and the forecast-vs-actual pairs. #}
{% macro is_rain_desc(col) -%}
    ({{ col }} ilike '%rain%' or {{ col }} ilike '%thunder%' or {{ col }} ilike '%drizzle%')
{%- endmacro %}
