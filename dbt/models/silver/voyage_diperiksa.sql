{{ config(materialized='view') }}
-- Rapikan tipe + tandai alasan tolak. Dedupe berdasarkan voyage_id.
with n as (
    select upper(trim(voyage_id)) as voyage_id, trim(kapal) as kapal, upper(trim(pol)) as pol, upper(trim(pod)) as pod,
           try_cast(etd as timestamp) as etd, try_cast(atd as timestamp) as atd,
           try_cast(eta as timestamp) as eta, try_cast(ata as timestamp) as ata, _ingested_at,
           row_number() over (partition by upper(trim(voyage_id)) order by _ingested_at) as rn
    from {{ source('bronze', 'shipping_voyages') }}
)
select *, case when rn > 1 then 'duplikat voyage_id'
               when voyage_id is null or voyage_id = '' then 'voyage_id kosong'
               when eta is null then 'eta tidak terbaca' end as alasan_tolak
from n
