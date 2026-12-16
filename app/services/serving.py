"""Read-only access to MaritimeIQ trusted analytics."""

import json

from pathlib import Path

import duckdb

from app.pipeline.publisher import GOLD_TABLES


ROOT = Path(__file__).resolve().parents[2]

SERVING_PATH = (
    ROOT / "data/runtime/serving.duckdb"
)

HISTORY_PATH = (
    ROOT / "data/runtime/pipeline_history.jsonl"
)


def connect_serving():

    if not SERVING_PATH.is_file():
        raise FileNotFoundError(
            "Trusted serving database unavailable"
        )

    return duckdb.connect(
        str(SERVING_PATH),
        read_only=True,
        config={
            "enable_external_access": "false",
            "threads": "1",
            "memory_limit": "256MB",
        }
    )


def get_data_status():

    with connect_serving() as conn:

        row = conn.execute("""
            SELECT
                run_id,
                data_per,
                published_at
            FROM ops.publication
        """).fetchone()

    latest = None

    if HISTORY_PATH.exists():

        lines = [
            line for line in
            HISTORY_PATH.read_text().splitlines()
            if line.strip()
        ]

        if lines:
            latest = json.loads(lines[-1])

    latest_status = (
        latest["status"] if latest else "unknown"
    )

    using_last_known_good = (
        latest_status == "failed"
    )

    return {
        "serving_available": True,
        "published_run_id": row[0],
        "data_per": row[1],
        "published_at": str(row[2]),
        "latest_pipeline_status": latest_status,
        "using_last_known_good": using_last_known_good,
        "latest_pipeline_error": (
            latest.get("error") if latest else None
        )
    }


def get_gold_schema():

    with connect_serving() as conn:

        rows = conn.execute("""
            SELECT
                table_name,
                column_name,
                data_type
            FROM information_schema.columns
            WHERE table_schema = 'gold'
            ORDER BY table_name, ordinal_position
        """).fetchall()

    result = {}

    for table, column, dtype in rows:

        if table not in GOLD_TABLES:
            continue

        result.setdefault(
            f"gold.{table}", []
        ).append({
            "column": column,
            "type": dtype,
        })

    return result
