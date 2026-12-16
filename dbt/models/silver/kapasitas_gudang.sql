select upper(trim(gudang)) as gudang, try_cast(kapasitas_box as integer) as kapasitas_box
from {{ source('bronze', 'logistik_kapasitas') }}
