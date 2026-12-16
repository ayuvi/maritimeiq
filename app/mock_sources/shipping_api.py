"""Simulated Shipping REST API for MaritimeIQ."""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SCENARIO = os.getenv("MARITIMEIQ_SCENARIO", "normal")

ALLOWED_SCENARIOS = {"normal", "telat", "rusak"}

if SCENARIO not in ALLOWED_SCENARIOS:
    raise ValueError(f"Invalid scenario: {SCENARIO}")

SOURCE_DIR = (
    PROJECT_ROOT
    / "data"
    / "source"
    / SCENARIO
)

app = FastAPI(
    title="MaritimeIQ Mock Shipping API",
    description="Simulated maritime shipping source system.",
    version="1.0.0"
)


def read_json(path: Path):
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Source file not found: {path.name}"
        )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


@app.get("/")
def root():
    return {
        "service": "MaritimeIQ Mock Shipping API",
        "scenario": SCENARIO,
        "status": "running"
    }


@app.get("/health")
def health():
    required_files = [
        SOURCE_DIR / "shipping" / "voyages.json",
        SOURCE_DIR / "shipping" / "manifest.json",
        SOURCE_DIR / "_meta.json"
    ]

    available = all(
        path.is_file() for path in required_files
    )

    if not available:
        raise HTTPException(
            status_code=503,
            detail="Required source files unavailable"
        )

    return {
        "status": "healthy",
        "scenario": SCENARIO,
        "source_available": True
    }


@app.get("/voyages")
def get_voyages():
    return read_json(
        SOURCE_DIR / "shipping" / "voyages.json"
    )


@app.get("/manifest")
def get_manifest():
    return read_json(
        SOURCE_DIR / "shipping" / "manifest.json"
    )


@app.get("/metadata")
def get_metadata():
    return read_json(
        SOURCE_DIR / "_meta.json"
    )
