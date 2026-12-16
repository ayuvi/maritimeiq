"""Safe publication of validated MaritimeIQ Gold data."""

import os
from pathlib import Path
from uuid import uuid4

import duckdb


GOLD_TABLES = [
    "perjalanan_kontainer",
    "risiko_demurrage",
    "ketepatan_voyage",
    "kinerja_terminal_harian",
    "pengiriman_darat_harian",
]


def publish_gold(
    warehouse: Path,
    serving: Path,
    run_id: str,
    data_per: str
) -> dict:

    warehouse = warehouse.resolve()
    serving = serving.resolve()

    if warehouse == serving:
        raise ValueError(
            "Working and serving databases must differ"
        )

    if not warehouse.is_file():
        raise FileNotFoundError(warehouse)

    serving.parent.mkdir(
        parents=True, exist_ok=True
    )

    temporary = serving.with_name(
        f".serving-{uuid4().hex}.duckdb"
    )

    counts = {}

    try:

        with duckdb.connect(str(temporary)) as conn:

            source_path = str(warehouse).replace(
                "'", "''"
            )

            conn.execute(f"""
                ATTACH '{source_path}'
                AS candidate (READ_ONLY)
            """)

            conn.execute("CREATE SCHEMA gold")
            conn.execute("CREATE SCHEMA ops")

            for table in GOLD_TABLES:

                conn.execute(f"""
                    CREATE TABLE gold.{table} AS
                    SELECT *
                    FROM candidate.gold.{table}
                """)

                source_count = conn.execute(f"""
                    SELECT COUNT(*)
                    FROM candidate.gold.{table}
                """).fetchone()[0]

                target_count = conn.execute(f"""
                    SELECT COUNT(*)
                    FROM gold.{table}
                """).fetchone()[0]

                if source_count != target_count:
                    raise ValueError(
                        f"Publication mismatch: {table}"
                    )

                counts[table] = target_count

                print(
                    f"[PUBLISHED STAGING] "
                    f"gold.{table}: {target_count} rows"
                )

            conn.execute("""
                CREATE TABLE ops.publication (
                    run_id VARCHAR,
                    data_per VARCHAR,
                    published_at TIMESTAMPTZ
                )
            """)

            conn.execute("""
                INSERT INTO ops.publication
                VALUES (?, ?, current_timestamp)
            """, [run_id, data_per])

            conn.execute("DETACH candidate")
            conn.execute("CHECKPOINT")

        os.replace(temporary, serving)

    finally:

        if temporary.exists():
            temporary.unlink()

    print("[PASS] Gold publication completed")

    return {
        "status": "published",
        "run_id": run_id,
        "data_per": data_per,
        "tables": counts,
    }
