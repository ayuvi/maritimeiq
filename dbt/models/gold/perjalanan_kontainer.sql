-- 1 baris per kontainer: manifest kapal + kejadian terminal + penerimaan gudang, digabung lewat container_no.
with d as (
    select container_no,
           min(event_ts) filter (where event_type = 'DISCHARGE') as discharge_ts,
           min(event_ts) filter (where event_type = 'GATE_OUT') as gate_out_ts
    from {{ ref('terminal_events') }} group by 1
), g as (
    select container_no, min(gudang) as gudang, min(tiba_ts) as tiba_gudang_ts, max(kosong_kembali_ts) as kosong_kembali_ts
    from {{ ref('gudang') }} group by 1
)
select m.container_no, m.ukuran_ft, m.voyage_id, v.kapal, v.pol, v.pod, v.eta, v.ata,
       d.discharge_ts, d.gate_out_ts, g.gudang, g.tiba_gudang_ts, g.kosong_kembali_ts,
       case when d.discharge_ts is not null
            then round(date_diff('minute', d.discharge_ts, coalesce(d.gate_out_ts, cast('{{ var("data_per") }}' as timestamp))) / 1440.0, 2) end as dwelling_time_hari,
       d.discharge_ts is not null and d.gate_out_ts is null as dwelling_berjalan,
       case when g.kosong_kembali_ts is not null then 'kosong dikembalikan'
            when g.tiba_gudang_ts is not null then 'di gudang'
            when d.gate_out_ts is not null then 'di jalan ke gudang'
            when d.discharge_ts is not null then 'di terminal'
            when v.ata is not null then 'kapal sudah tiba'
            else 'di kapal' end as status_terakhir
from {{ ref('manifest') }} m
join {{ ref('voyage') }} v using (voyage_id)
left join d using (container_no)
left join g using (container_no)
