"""Business glossary for MaritimeIQ analytics."""


GLOSSARY = {
    "container_360": (
        "End-to-end container journey from shipping "
        "manifest, terminal discharge, gate out, "
        "warehouse arrival and empty return."
    ),

    "box": (
        "Physical container count. "
        "One container equals one box."
    ),

    "teu": (
        "Twenty-foot Equivalent Unit. "
        "20-foot container = 1 TEU; "
        "40-foot container = 2 TEU."
    ),

    "demurrage": (
        "Risk of charges when a container remains "
        "inside the terminal beyond applicable free time."
    ),

    "detention": (
        "Risk of charges when a container remains "
        "outside the terminal beyond applicable free time."
    ),

    "free_time": (
        "Allowed period before demurrage or "
        "detention charges apply."
    ),

    "dwelling_time": (
        "Container duration at terminal. Use "
        "dwelling_time_hari from perjalanan_kontainer."
    ),

    "voyage_performance": (
        "Compare actual arrival (ATA) against ETA. "
        "Use status and selisih_jam from ketepatan_voyage."
    ),

    "warehouse_utilization": (
        "Warehouse occupancy relative to capacity. "
        "Use utilisasi_persen from "
        "pengiriman_darat_harian."
    ),

    "risk_records": (
        "Rows in risiko_demurrage represent risk "
        "records, not necessarily unique containers. "
        "Filter jenis_risiko when distinguishing "
        "demurrage from detention. Use COUNT DISTINCT "
        "container_no for unique container counts."
    ),

    "estimated_cost": (
        "Synthetic estimated charges in Indonesian "
        "Rupiah. estimasi_biaya_rp represents the "
        "estimated current charge. "
        "Do not present estimates as actual invoices."
    ),

    "data_snapshot": (
        "data_per represents the analytical snapshot "
        "time. published_at is the time the snapshot "
        "was published."
    ),

    "last_known_good": (
        "Previous validated Gold snapshot retained "
        "when a later pipeline execution fails."
    ),
}


def get_business_glossary():
    return GLOSSARY.copy()
