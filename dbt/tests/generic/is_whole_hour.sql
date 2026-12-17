{# R1: timestamps must sit exactly on the hour, or the hourly join silently drops them. #}
{% test is_whole_hour(model, column_name) %}
select * from {{ model }}
where {{ column_name }} is not null
  and {{ column_name }} <> date_trunc('hour', {{ column_name }})
{% endtest %}
