-- A generic test for the YAML: the freshness promise. Fails when the column's latest value is older than `hours`,
-- or when the table is empty: the data is late.
{% test fresher_than(model, column_name, hours) %}
select max({{ column_name }}) as latest
from {{ model }}
having max({{ column_name }}) is null
    or max({{ column_name }}) < current_timestamp - interval '{{ hours }} hours'
{% endtest %}
