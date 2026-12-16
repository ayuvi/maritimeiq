{{ config(materialized='view') }}
with n as (
    select trim(event_id) as event_id, upper(replace(trim(container_no), ' ', '')) as container_no, upper(trim(event_type)) as event_type,
           try_cast(event_ts as timestamp) as event_ts, upper(trim(terminal)) as terminal, try_cast(ukuran_ft as integer) as ukuran_ft, _ingested_at,
           row_number() over (partition by trim(event_id) order by _ingested_at) as rn
    from {{ source('bronze', 'terminal_events') }}
)
select *, case when rn > 1 then 'duplikat event_id'
               when container_no is null or container_no = '' then 'container_no kosong'
               when not {{ iso6346_valid('container_no') }} then 'check digit container_no salah'
               when event_ts is null then 'event_ts tidak terbaca'
               when event_ts > cast('{{ var("data_per") }}' as timestamp) + interval 1 day then 'event_ts di masa depan'
               when ukuran_ft not in (20, 40) then 'ukuran_ft di luar batas' end as alasan_tolak
from n
