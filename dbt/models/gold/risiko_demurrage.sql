-- Eksposur terbuka: (1) demurrage = kontainer sudah dibongkar tapi belum gate out; (2) detention = sudah gate out tapi kosong belum dikembalikan.
-- Hanya yang lewat free time atau berakhir dalam 3 hari. Tarif di seed tarif_free_time (ilustrasi, bukan tarif nyata).
with hari as (select cast(cast('{{ var("data_per") }}' as timestamp) as date) as hari_ini),
dasar as (
    select p.container_no, p.ukuran_ft, p.pod as terminal, p.discharge_ts, p.gate_out_ts,
           case when p.gate_out_ts is null then 'demurrage' else 'detention' end as jenis_risiko,
           case when p.gate_out_ts is null then cast(p.discharge_ts as date) + t.free_time_demurrage_hari
                else cast(p.gate_out_ts as date) + t.free_time_detention_hari end as free_time_berakhir,
           case when p.gate_out_ts is null then t.tarif_demurrage_per_hari else t.tarif_detention_per_hari end as tarif_per_hari
    from {{ ref('perjalanan_kontainer') }} p join {{ ref('tarif_free_time') }} t using (ukuran_ft)
    where (p.discharge_ts is not null and p.gate_out_ts is null) or (p.gate_out_ts is not null and p.kosong_kembali_ts is null)
), hit as (
    select d.*, date_diff('day', h.hari_ini, d.free_time_berakhir) as hari_tersisa,
           greatest(0, date_diff('day', d.free_time_berakhir, h.hari_ini)) as hari_kena_biaya,
           greatest(0, date_diff('day', d.free_time_berakhir, h.hari_ini + 3)) as hari_kena_biaya_3_hari
    from dasar d cross join hari h
)
select container_no || '-' || jenis_risiko as risiko_id, container_no, ukuran_ft, terminal, jenis_risiko, discharge_ts, gate_out_ts,
       free_time_berakhir, hari_tersisa,
       case when hari_tersisa < 0 then 'lewat free time' else 'mendekati' end as status,
       hari_kena_biaya, hari_kena_biaya * tarif_per_hari as estimasi_biaya_rp,
       hari_kena_biaya_3_hari * tarif_per_hari as estimasi_biaya_3_hari_rp
from hit where hari_tersisa <= 3
