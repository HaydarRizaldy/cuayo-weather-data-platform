{# Fails when the share of null values exceeds max_rate (0..1). Optional `where` filter. #}
{% test null_rate_below(model, column_name, max_rate, where=none) %}
select null_rate
from (
    select avg(case when {{ column_name }} is null then 1.0 else 0.0 end) as null_rate
    from {{ model }}
    {% if where %} where {{ where }} {% endif %}
) r
where null_rate > {{ max_rate }}
{% endtest %}
