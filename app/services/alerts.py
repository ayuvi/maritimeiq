"""Deterministic operational alerts for MaritimeIQ."""

from app.services.serving import connect_serving


def get_operational_alerts():

    with connect_serving() as conn:

        publication = conn.execute("""
            SELECT run_id, data_per, published_at
            FROM ops.publication
        """).fetchone()

        cursor = conn.execute("""
            SELECT
                risiko_id,
                container_no,
                terminal,
                jenis_risiko,
                free_time_berakhir,
                hari_tersisa,
                status,
                estimasi_biaya_rp,
                estimasi_biaya_3_hari_rp
            FROM gold.risiko_demurrage
            WHERE hari_tersisa <= 2
            ORDER BY
                hari_tersisa ASC,
                estimasi_biaya_rp DESC
        """)

        columns = [
            item[0] for item in cursor.description
        ]

        alerts = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return {
        "published_run_id": publication[0],
        "data_per": publication[1],
        "published_at": str(publication[2]),
        "alert_threshold_days": 2,
        "has_alerts": bool(alerts),
        "total_alerts": len(alerts),
        "unique_containers": len({
            row["container_no"] for row in alerts
        }),
        "total_estimated_cost_rp": sum(
            row["estimasi_biaya_rp"] or 0
            for row in alerts
        ),
        "alerts": alerts,
    }
