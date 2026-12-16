"""Reusable data connectors for MaritimeIQ."""

from pathlib import Path

import httpx
import pandas as pd

from app.ingestion.contracts import DatasetContract


def resolve_source_path(root: Path, relative_path: str) -> Path:
    """Resolve a source file within the scenario directory."""

    root = root.resolve()
    path = (root / relative_path).resolve()

    if not path.is_relative_to(root):
        raise ValueError("Source path escapes data directory")

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


def read_rest(url: str) -> pd.DataFrame:
    """Read JSON records from a REST endpoint."""

    with httpx.Client(timeout=30) as client:
        response = client.get(url)
        response.raise_for_status()
        records = response.json()

    if not isinstance(records, list):
        raise ValueError("REST response must be a list")

    if not all(isinstance(row, dict) for row in records):
        raise ValueError("REST records must be objects")

    return pd.DataFrame(records)


def read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV source without automatic type conversion."""

    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        na_values=[""]
    )


def read_excel(path: Path, sheet: str) -> pd.DataFrame:
    """Read one Excel worksheet."""

    return pd.read_excel(
        path,
        sheet_name=sheet,
        dtype=str,
        keep_default_na=False,
        na_values=[""]
    )


def extract_dataset(
    dataset: DatasetContract,
    source_root: Path
) -> pd.DataFrame:

    connection = dataset.koneksi

    if connection.tipe == "rest":
        return read_rest(connection.url)

    if connection.tipe == "csv":
        path = resolve_source_path(
            source_root, connection.path
        )
        return read_csv(path)

    if connection.tipe == "excel":
        path = resolve_source_path(
            source_root, connection.path
        )
        return read_excel(path, connection.sheet)

    raise ValueError(
        f"Unsupported connector: {connection.tipe}"
    )
