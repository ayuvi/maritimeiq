{# Validasi nomor kontainer ISO 6346: 3 huruf pemilik + U/J/Z + 6 digit serial + 1 check digit. #}
{% macro iso6346_valid(col) %}
(case when {{ col }} is not null and regexp_matches({{ col }}, '^[A-Z]{3}[UJZ][0-9]{7}$') then
  try_cast(substr({{ col }}, 11, 1) as integer) = (
  {%- for i in range(1, 11) %}
    (case when substr({{ col }}, {{ i }}, 1) between '0' and '9' then try_cast(substr({{ col }}, {{ i }}, 1) as integer)
          else [10,12,13,14,15,16,17,18,19,20,21,23,24,25,26,27,28,29,30,31,32,34,35,36,37,38][instr('ABCDEFGHIJKLMNOPQRSTUVWXYZ', substr({{ col }}, {{ i }}, 1))] end) * {{ 2 ** (i - 1) }}{{ ' +' if not loop.last }}
  {%- endfor %}
  ) % 11 % 10
else false end)
{% endmacro %}

{% test container_iso6346(model, column_name) %}
select {{ column_name }} from {{ model }} where not {{ iso6346_valid(column_name) }}
{% endtest %}

{# Data terlambat: tanggal terbaru di kolom harus >= tanggal data_per dikurangi max_umur_hari. #}
{% test data_terbaru(model, column_name, max_umur_hari=1) %}
select max(cast({{ column_name }} as date)) as tanggal_terakhir from {{ model }}
having max(cast({{ column_name }} as date)) is null
    or max(cast({{ column_name }} as date)) < cast('{{ var("data_per") }}' as date) - interval {{ max_umur_hari }} day
{% endtest %}

{% test tidak_negatif(model, column_name) %}
select {{ column_name }} from {{ model }} where {{ column_name }} < 0
{% endtest %}
