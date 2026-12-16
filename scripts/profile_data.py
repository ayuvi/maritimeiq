"""Profile raw MaritimeIQ datasets before ingestion."""

from pathlib import Path
import argparse
import pandas as pd


def load_datasets(root):
    return {
        "shipping_voyages": pd.read_json(
            root / "shipping/voyages.json"
        ),
        "shipping_manifest": pd.read_json(
            root / "shipping/manifest.json"
        ),
        "terminal_events": pd.read_csv(
            root / "terminal/terminal_events.csv"
        ),
        "terminal_berth": pd.read_csv(
            root / "terminal/terminal_berth.csv"
        ),
        "logistik_trucking": pd.read_excel(
            root / "logistik/logistik.xlsx",
            sheet_name="trucking"
        ),
        "logistik_gudang": pd.read_excel(
            root / "logistik/logistik.xlsx",
            sheet_name="gudang"
        ),
        "logistik_kapasitas": pd.read_excel(
            root / "logistik/logistik.xlsx",
            sheet_name="kapasitas"
        ),
    }


BUSINESS_KEYS = {
    "shipping_voyages": ["voyage_id"],
    "shipping_manifest": ["container_no"],
    "terminal_events": ["event_id"],
    "terminal_berth": ["voyage_id", "terminal"],
    "logistik_trucking": ["trip_id"],
    "logistik_gudang": ["container_no"],
    "logistik_kapasitas": ["gudang"],
}


def profile_dataset(name, df):
    keys = BUSINESS_KEYS[name]

    print("\n" + "=" * 60)
    print(f"DATASET: {name}")
    print("=" * 60)

    print(f"Rows             : {len(df)}")
    print(f"Columns          : {len(df.columns)}")
    print(f"Duplicate rows   : {df.duplicated().sum()}")
    print(f"Business key     : {', '.join(keys)}")
    print(
        f"Duplicate keys   : "
        f"{df.duplicated(subset=keys).sum()}"
    )
    print(
        f"Null key rows    : "
        f"{df[keys].isna().any(axis=1).sum()}"
    )

    print("\nColumn profile:")

    column_profile = pd.DataFrame({
        "column": df.columns,
        "dtype": df.dtypes.astype(str).values,
        "null_count": df.isna().sum().values,
        "distinct_count": df.nunique().values,
    })

    print(column_profile.to_string(index=False))

    print("\nSample records:")
    print(df.head(2).to_string(index=False))

    return {
        "dataset": name,
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_keys": int(
            df.duplicated(subset=keys).sum()
        ),
        "null_cells": int(df.isna().sum().sum()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario",
        choices=["normal", "telat", "rusak"],
        default="normal"
    )
    args = parser.parse_args()

    root = Path("data/source") / args.scenario

    print("MARITIMEIQ - RAW DATA PROFILING")
    print(f"Scenario: {args.scenario}")

    datasets = load_datasets(root)

    summary = []

    for name, df in datasets.items():
        summary.append(profile_dataset(name, df))

    summary_df = pd.DataFrame(summary)

    print("\n===== DATA PROFILING SUMMARY =====")
    print(summary_df.to_string(index=False))

    print(f"\nTotal datasets: {len(datasets)}")
    print(f"Total rows: {summary_df['rows'].sum()}")
    print("Data profiling completed.")


if __name__ == "__main__":
    main()
