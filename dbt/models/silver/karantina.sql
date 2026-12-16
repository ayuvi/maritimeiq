-- Semua baris yang ditolak Silver, dengan alasannya. Dipantau lewat pipeline dan agent (cek_pipeline).
select 'shipping_voyages' as sumber, voyage_id as kunci, alasan_tolak as alasan from {{ ref('voyage_diperiksa') }} where alasan_tolak is not null
union all select 'shipping_manifest', container_no, alasan_tolak from {{ ref('manifest_diperiksa') }} where alasan_tolak is not null
union all select 'terminal_events', event_id, alasan_tolak from {{ ref('terminal_events_diperiksa') }} where alasan_tolak is not null
union all select 'terminal_berth', voyage_id || '/' || dermaga, alasan_tolak from {{ ref('terminal_berth_diperiksa') }} where alasan_tolak is not null
union all select 'logistik_trucking', trip_id, alasan_tolak from {{ ref('trucking_diperiksa') }} where alasan_tolak is not null
union all select 'logistik_gudang', container_no, alasan_tolak from {{ ref('gudang_diperiksa') }} where alasan_tolak is not null
