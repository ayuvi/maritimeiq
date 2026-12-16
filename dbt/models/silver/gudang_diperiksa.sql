{{ config(materialized='view') }}
with n as (
    select upper(replace(trim(container_no), ' ', '')) as container_no, upper(trim(gudang)) as gudang,
           try_cast(tiba_ts as timestamp) as tiba_ts, try_cast(kosong_kembali_ts as timestamp) as kosong_kembali_ts, _ingested_at,
           row_number() over (partition by upper(replace(trim(container_no), ' ', '')) order by _ingested_at) as rn
    from {{ source('bronze', 'logistik_gudang') }}
)
select *, case when rn > 1 then 'duplikat container_no'
               when container_no is null or container_no = '' then 'container_no kosong'
               when tiba_ts is null then 'tiba_ts kosong' end as alasan_tolak
from n
