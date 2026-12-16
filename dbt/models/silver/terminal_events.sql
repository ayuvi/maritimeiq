-- Silver: baris yang lolos pemeriksaan (alasan_tolak kosong). Baris ditolak ada di karantina.
select * exclude (rn, alasan_tolak) from {{ ref('terminal_events_diperiksa') }} where alasan_tolak is null
