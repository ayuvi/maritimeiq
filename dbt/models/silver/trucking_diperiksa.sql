{{ config(materialized='view') }}
with n as (
    select trim(trip_id) as trip_id, upper(replace(trim(container_no), ' ', '')) as container_no, upper(trim(gudang)) as gudang,
           trim(plat_truk) as plat_truk, try_cast(jadwal_antar as timestamp) as jadwal_antar, try_cast(aktual_antar as timestamp) as aktual_antar,
           upper(trim(status)) as status, _ingested_at,
           row_number() over (partition by trim(trip_id) order by _ingested_at) as rn
    from {{ source('bronze', 'logistik_trucking') }}
)
select *, case when rn > 1 then 'duplikat trip_id'
               when container_no is null or container_no = '' then 'container_no kosong'
               when not {{ iso6346_valid('container_no') }} then 'check digit container_no salah'
               when aktual_antar > cast('{{ var("data_per") }}' as timestamp) + interval 1 day then 'aktual_antar di masa depan' end as alasan_tolak
from n
