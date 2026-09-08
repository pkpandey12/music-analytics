{#
  Use the +schema value verbatim as the dataset name (e.g. "staging", "marts")
  instead of dbt's default of prefixing it with the target dataset. This gives
  us clean, predictable dataset names that match the ones setup_gcp.sh created.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
