-- A generic test for the YAML: fails on every row where the column is below 0.
{% test not_negative(model, column_name) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
