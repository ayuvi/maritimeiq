"""Contract-driven Bronze ingestion for MaritimeIQ."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import duckdb
import httpx
import pandas as pd

from app.ingestion.contracts import (
    PROJECT_ROOT,
    DatasetContract,
    load_contracts,
)

from app.ingestion.connectors import extract_dataset


ALLOWED_SCENARIOS = {"normal", "telat", "rusak"}


def validate_schema(
    df: pd.DataFrame,
    dataset: DatasetContract
) -> None:
    """Validate expected column structure."""

    expected = {
        column.nama
        for column in dataset.kolom
    }

    actual = set(df.columns)

    missing = expected - actual

    if missing:
        raise ValueError(
            f"{dataset.nama}: missing columns "
            f"{sorted(missing)}"
        )


def prepare_raw_data(
    df: pd.DataFrame,
    dataset: DatasetContract,
    source: str,
    run_id: str,
    ingested_at: datetime
) -> pd.DataFrame:
    """Preserve raw rows and attach ingestion metadata."""

    validate_schema(df, dataset)

    columns = [
        column.nama
        for column in dataset.kolom
    ]

    raw = df[columns].copy()

    for column in columns:
        raw[column] = raw[column].astype("string")

    raw["_source"] = source
    raw["_run_id"] = run_id
    raw["_ingested_at"] = ingested_at
    raw["_source_row_number"] = range(1, len(raw) + 1)

    return raw


def run_ingestion(
    scenario: str = "normal"
) -> dict:

    if scenario not in ALLOWED_SCENARIOS:
        raise ValueError(f"Invalid scenario: {scenario}")

    source_root = (
        PROJECT_ROOT / "data" / "source" / scenario
    )

    warehouse = Path(
        os.getenv(
            "WAREHOUSE_PATH",
            "data/runtime/warehouse.duckdb"
        )
    )

    if not warehouse.is_absolute():
        warehouse = PROJECT_ROOT / warehouse

    warehouse.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with (source_root / "_meta.json").open() as file:
        metadata = json.load(file)

    shipping_url = os.environ["SHIPPING_API_URL"]

    response = httpx.get(
        shipping_url.rstrip("/") + "/metadata",
        timeout=10
    )
    response.raise_for_status()

    api_meta = response.json()

    for key in ("skenario", "data_per", "seed"):
        if api_meta[key] != metadata[key]:
            raise ValueError(
                f"Source snapshot mismatch: {key}"
            )

    run_id = str(uuid4())
    ingested_at = datetime.now(timezone.utc)

    contracts = load_contracts()

    prepared = []

    print("===== MARITIMEIQ BRONZE INGESTION =====")
    print("Run ID:", run_id)
    print("Scenario:", scenario)
    print("Snapshot:", metadata["data_per"])
    print("Warehouse:", warehouse)
    print()

    for source in contracts:
        for dataset in source.dataset:

            df = extract_dataset(
                dataset,
                source_root
            )

            raw = prepare_raw_data(
                df,
                dataset,
                source.sumber,
                run_id,
                ingested_at
            )

            prepared.append(
                (source.sumber, dataset, raw)
            )

            print(
                f"[EXTRACTED] {dataset.tabel_bronze}: "
                f"{len(raw)} rows"
            )

    results = []

    with duckdb.connect(str(warehouse)) as conn:

        conn.execute("BEGIN TRANSACTION")

        try:

            conn.execute(
                "CREATE SCHEMA IF NOT EXISTS bronze"
            )

            conn.execute(
                "CREATE SCHEMA IF NOT EXISTS ops"
            )

            conn.execute("""
                CREATE TABLE IF NOT EXISTS ops.ingestion_log (
                    run_id VARCHAR,
                    scenario VARCHAR,
                    source_name VARCHAR,
                    table_name VARCHAR,
                    row_count BIGINT,
                    ingested_at TIMESTAMPTZ,
                    snapshot VARCHAR
                )
            """)

            for source, dataset, raw in prepared:

                table = dataset.tabel_bronze

                conn.register("incoming_data", raw)

                conn.execute(f"""
                    CREATE OR REPLACE TABLE bronze.{table}
                    AS SELECT * FROM incoming_data
                """)

                conn.unregister("incoming_data")

                count = conn.execute(f"""
                    SELECT COUNT(*) FROM bronze.{table}
                """).fetchone()[0]

                if count != len(raw):
                    raise ValueError(
                        f"Row count mismatch: {table}"
                    )

                conn.execute("""
                    INSERT INTO ops.ingestion_log
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, [
                    run_id,
                    scenario,
                    source,
                    table,
                    count,
                    ingested_at,
                    metadata["data_per"]
                ])

                results.append({
                    "source": source,
                    "table": table,
                    "rows": count
                })

                print(
                    f"[LOADED] bronze.{table}: "
                    f"{count} rows"
                )

            conn.execute("COMMIT")

        except Exception:
            conn.execute("ROLLBACK")
            raise

    summary = {
        "status": "success",
        "run_id": run_id,
        "scenario": scenario,
        "data_per": metadata["data_per"],
        "datasets": len(results),
        "total_rows": sum(
            item["rows"] for item in results
        ),
        "tables": results
    }

    return summary


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=["normal", "telat", "rusak"],
        default="normal"
    )

    args = parser.parse_args()

    result = run_ingestion(args.scenario)

    print()
    print("===== INGESTION SUMMARY =====")
    print(json.dumps(result, indent=2))
