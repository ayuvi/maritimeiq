"""Deterministic executive analytics for MaritimeIQ."""

from app.services.serving import connect_serving


def get_dashboard_data():

    with connect_serving() as conn:

        def query(sql):
            cursor = conn.execute(sql)
            columns = [
                item[0] for item in cursor.description
            ]
            return [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

        publication = query("""
            SELECT *
            FROM ops.publication
        """)[0]

        containers = query("""
            SELECT
                COUNT(DISTINCT container_no)
                    AS total_containers,
                COALESCE(
                    SUM(
                        CASE
                            WHEN ukuran_ft = 20 THEN 1
                            WHEN ukuran_ft = 40 THEN 2
                            ELSE 0
                        END
                    ), 0
                ) AS total_teu
            FROM gold.perjalanan_kontainer
        """)[0]

        risks = query("""
            SELECT
                COUNT(*) AS risk_records,
                COUNT(DISTINCT container_no)
                    AS unique_containers,
                COUNT(DISTINCT CASE
                    WHEN hari_tersisa <= 2
                    THEN container_no
                END) AS alerted_containers,
                COALESCE(
                    SUM(estimasi_biaya_rp), 0
                ) AS estimated_cost_rp
            FROM gold.risiko_demurrage
        """)[0]

        risk_breakdown = query("""
            SELECT
                jenis_risiko,
                status,
                COUNT(*) AS risk_records,
                SUM(estimasi_biaya_rp)
                    AS estimated_cost_rp
            FROM gold.risiko_demurrage
            GROUP BY jenis_risiko, status
            ORDER BY jenis_risiko, status
        """)

        voyage = query("""
            SELECT
                COUNT(*) AS total_voyages,
                COUNT(*) FILTER (
                    WHERE status IN (
                        'tepat', 'lebih_awal'
                    )
                ) AS on_time,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE status IN (
                            'tepat', 'lebih_awal'
                        )
                    ) / NULLIF(COUNT(*), 0),
                    2
                ) AS on_time_percent
            FROM gold.ketepatan_voyage
        """)[0]

        terminal = query("""
            SELECT
                terminal,
                SUM(box_dibongkar) AS total_boxes,
                SUM(teu_dibongkar) AS total_teu
            FROM gold.kinerja_terminal_harian
            GROUP BY terminal
            ORDER BY total_boxes DESC
        """)

        warehouse = query("""
            SELECT
                gudang,
                MAX(utilisasi_persen)
                    AS max_utilisasi_persen
            FROM gold.pengiriman_darat_harian
            GROUP BY gudang
            ORDER BY max_utilisasi_persen DESC
        """)

        container_status = query("""
            SELECT
                status_terakhir,
                COUNT(*) AS total
            FROM gold.perjalanan_kontainer
            GROUP BY status_terakhir
            ORDER BY total DESC
        """)

    return {
        "publication": publication,
        "containers": containers,
        "risks": risks,
        "risk_breakdown": risk_breakdown,
        "voyage": voyage,
        "terminal": terminal,
        "warehouse": warehouse,
        "container_status": container_status,
    }
