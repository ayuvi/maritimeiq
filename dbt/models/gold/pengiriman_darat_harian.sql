-- Per gudang per hari: trip trucking (berdasarkan tanggal jadwal), keterlambatan, dan utilisasi (box di gudang akhir hari / kapasitas).
with spine as (
    select cast(d as date) as tanggal
    from generate_series(cast((select min(tiba_ts) from {{ ref('gudang') }}) as date), cast('{{ var("data_per") }}' as date), interval 1 day) t(d)
), gk as (
    select s.tanggal, k.gudang, k.kapasitas_box from spine s cross join {{ ref('kapasitas_gudang') }} k
), trip as (
    select gudang, cast(jadwal_antar as date) as tanggal, count(*) as jumlah_trip,
           count(*) filter (where aktual_antar > jadwal_antar) as trip_terlambat,
           round(avg(date_diff('minute', jadwal_antar, aktual_antar)) filter (where aktual_antar > jadwal_antar), 0) as rata_keterlambatan_menit
    from {{ ref('trucking') }} where aktual_antar is not null group by 1, 2
), isi as (
    select gk.tanggal, gk.gudang, count(g.container_no) as box_di_gudang
    from gk left join {{ ref('gudang') }} g
      on g.gudang = gk.gudang and g.tiba_ts < gk.tanggal + interval 1 day
     and (g.kosong_kembali_ts is null or g.kosong_kembali_ts >= gk.tanggal + interval 1 day)
    group by 1, 2
)
select gk.tanggal, gk.gudang, coalesce(t.jumlah_trip, 0) as jumlah_trip, coalesce(t.trip_terlambat, 0) as trip_terlambat,
       t.rata_keterlambatan_menit, i.box_di_gudang, gk.kapasitas_box,
       round(100.0 * i.box_di_gudang / gk.kapasitas_box, 1) as utilisasi_persen
from gk join isi i using (tanggal, gudang) left join trip t using (tanggal, gudang)
