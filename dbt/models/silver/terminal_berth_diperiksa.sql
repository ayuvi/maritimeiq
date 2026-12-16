{{ config(materialized='view') }}
with n as (
    select upper(trim(voyage_id)) as voyage_id, upper(trim(terminal)) as terminal, trim(dermaga) as dermaga,
           try_cast(sandar_ts as timestamp) as sandar_ts, try_cast(tolak_ts as timestamp) as tolak_ts,
           try_cast(box_dimuat as integer) as box_dimuat, try_cast(teu_dimuat as integer) as teu_dimuat, _ingested_at,
           row_number() over (partition by upper(trim(voyage_id)), upper(trim(terminal)), trim(dermaga) order by _ingested_at) as rn
    from {{ source('bronze', 'terminal_berth') }}
)
select *, case when rn > 1 then 'duplikat panggilan kapal'
               when sandar_ts is null or tolak_ts is null then 'waktu sandar/tolak kosong'
               when tolak_ts < sandar_ts then 'tolak_ts sebelum sandar_ts' end as alasan_tolak
from n
