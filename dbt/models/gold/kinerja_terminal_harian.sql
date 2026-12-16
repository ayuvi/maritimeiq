-- Per terminal per hari: box dan TEU dibongkar (dari kejadian DISCHARGE), dimuat dan waktu sandar (dari panggilan kapal pada tanggal sandar).
with bong as (
    select terminal, cast(event_ts as date) as tanggal, count(*) as box_dibongkar, sum(case when ukuran_ft = 40 then 2 else 1 end) as teu_dibongkar
    from {{ ref('terminal_events') }} where event_type = 'DISCHARGE' group by 1, 2
), sand as (
    select terminal, cast(sandar_ts as date) as tanggal, count(*) as jumlah_sandar, sum(box_dimuat) as box_dimuat, sum(teu_dimuat) as teu_dimuat,
           round(avg(date_diff('minute', sandar_ts, tolak_ts)) / 60.0, 1) as rata_waktu_sandar_jam
    from {{ ref('terminal_berth') }} group by 1, 2
)
select terminal, tanggal,
       coalesce(box_dibongkar, 0) as box_dibongkar, coalesce(teu_dibongkar, 0) as teu_dibongkar,
       coalesce(box_dimuat, 0) as box_dimuat, coalesce(teu_dimuat, 0) as teu_dimuat,
       coalesce(jumlah_sandar, 0) as jumlah_sandar, rata_waktu_sandar_jam
from bong full outer join sand using (terminal, tanggal)
