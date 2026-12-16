"""Load and validate MaritimeIQ data contracts."""

from pathlib import Path
import os
import re

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, model_validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

CONTRACT_DIR = PROJECT_ROOT / "contracts"


class ColumnContract(BaseModel):
    nama: str
    tipe: str
    wajib: bool = False


class ConnectionContract(BaseModel):
    tipe: str
    url: str | None = None
    path: str | None = None
    sheet: str | None = None

    @model_validator(mode="after")
    def validate_connection(self):
        supported = {"rest", "csv", "excel"}

        if self.tipe not in supported:
            raise ValueError(
                f"Unsupported connector: {self.tipe}"
            )

        if self.tipe == "rest" and not self.url:
            raise ValueError("REST connector requires url")

        if self.tipe in {"csv", "excel"} and not self.path:
            raise ValueError(
                f"{self.tipe} connector requires path"
            )

        if self.tipe == "excel" and not self.sheet:
            raise ValueError(
                "Excel connector requires sheet"
            )

        return self


class DatasetContract(BaseModel):
    nama: str
    tabel_bronze: str
    koneksi: ConnectionContract
    kolom: list[ColumnContract] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dataset(self):
        if not re.fullmatch(
            r"[a-z_][a-z0-9_]*",
            self.tabel_bronze
        ):
            raise ValueError(
                f"Invalid table name: {self.tabel_bronze}"
            )

        names = [column.nama for column in self.kolom]

        if len(names) != len(set(names)):
            raise ValueError(
                f"Duplicate column definitions: {self.nama}"
            )

        return self


class SourceContract(BaseModel):
    sumber: str
    lini_bisnis: str
    pemilik: str
    kontak_pemilik: str
    deskripsi: str
    jadwal_update: str
    batas_telat_jam: int = Field(gt=0)
    dataset: list[DatasetContract] = Field(min_length=1)


def expand_environment(value):
    """Resolve ${VARIABLE} placeholders."""

    if isinstance(value, str):

        def replace(match):
            variable = match.group(1)

            if variable not in os.environ:
                raise ValueError(
                    f"Environment variable not set: {variable}"
                )

            return os.environ[variable]

        return re.sub(
            r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}",
            replace,
            value
        )

    if isinstance(value, dict):
        return {
            key: expand_environment(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            expand_environment(item)
            for item in value
        ]

    return value


def load_contracts(
    directory: Path = CONTRACT_DIR
) -> list[SourceContract]:

    contracts = []
    source_names = set()
    table_names = set()

    for path in sorted(directory.glob("*.yaml")):

        if path.name.startswith("_"):
            continue

        with path.open("r", encoding="utf-8") as file:
            raw = yaml.safe_load(file)

        resolved = expand_environment(raw)

        contract = SourceContract.model_validate(resolved)

        if contract.sumber in source_names:
            raise ValueError(
                f"Duplicate source: {contract.sumber}"
            )

        source_names.add(contract.sumber)

        for dataset in contract.dataset:

            if dataset.tabel_bronze in table_names:
                raise ValueError(
                    f"Duplicate Bronze table: "
                    f"{dataset.tabel_bronze}"
                )

            table_names.add(dataset.tabel_bronze)

        contracts.append(contract)

    if not contracts:
        raise ValueError("No active data contracts found")

    return contracts
