{{ config(materialized='view') }}
with n as (
    select upper(trim(voyage_id)) as voyage_id, upper(replace(trim(container_no), ' ', '')) as container_no,
           try_cast(ukuran_ft as integer) as ukuran_ft, trim(bl_no) as bl_no, _ingested_at,
           row_number() over (partition by upper(replace(trim(container_no), ' ', '')) order by _ingested_at) as rn
    from {{ source('bronze', 'shipping_manifest') }}
)
select *, case when rn > 1 then 'duplikat container_no'
               when container_no is null or container_no = '' then 'container_no kosong'
               when not {{ iso6346_valid('container_no') }} then 'check digit container_no salah'
               when ukuran_ft not in (20, 40) then 'ukuran_ft di luar batas' end as alasan_tolak
from n
