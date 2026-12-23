{% macro within(ts, days) -%}
coalesce({{ ts }} < u.signed_up_at + interval {{ days }} day, false)
{%- endmacro %}
