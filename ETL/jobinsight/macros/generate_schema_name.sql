{#
    Utilise le nom de schema tel qu'il est configure (datalake, staging, entrepot...)
    au lieu du comportement par defaut de dbt qui le prefixe (ex. "entrepot_staging").
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
