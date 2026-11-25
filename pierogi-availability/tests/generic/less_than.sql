-- A generic test for the YAML: fails on every row where the column is not below `value`.
{% test less_than(model, column_name, value) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} >= {{ value }}
{% endtest %}
