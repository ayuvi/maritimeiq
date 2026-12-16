-- Selisih ETA vs ATA per voyage (hanya yang sudah tiba). selisih_jam positif = terlambat. Tepat bila |selisih| <= 6 jam.
select v.voyage_id, v.kapal, a.nama || ' - ' || b.nama as rute, v.pol, v.pod, v.eta, v.ata,
       round(date_diff('minute', v.eta, v.ata) / 60.0, 1) as selisih_jam,
       case when date_diff('minute', v.eta, v.ata) > 360 then 'terlambat'
            when date_diff('minute', v.eta, v.ata) < -360 then 'lebih awal' else 'tepat' end as status,
       cast(date_trunc('week', v.ata) as date) as minggu_ata
from {{ ref('voyage') }} v
join {{ ref('pelabuhan') }} a on a.kode = v.pol
join {{ ref('pelabuhan') }} b on b.kode = v.pod
where v.ata is not null
