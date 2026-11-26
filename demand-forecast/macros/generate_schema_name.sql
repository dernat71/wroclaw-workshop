{#- Every model lands in <product>_private or <product>_public, whatever the target, as on the platform. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}
    {%- else -%}{{ var('product') }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
